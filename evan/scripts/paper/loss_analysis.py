"""清单的框已经放对的小目标，到 agent 的场景里去了哪（不跑 agent，只用已存的场景、清单和决定重新配对）。

回答 TA 11-29 的问题："为什么重建这一步会丢掉清单里已经定位对的物体"。四件事：
1. 去向：清单框过判据 D 的每个 50 cm 以下目标，在 agent 场景里是 建对 / 配上但摆错 / 没配上；再按 agent 对那条清单条目的决定细分。
2. agent 把"建了"的实例放在离清单框多远的地方（中心位移、最长边之比）。
3. 反事实：把每个"建了"的实例的框换回它那条清单条目的框再打分（等于"照清单的位置放、不再挪"），看能多对几个。
   这不是一次 agent 运行，是上限式的估计：agent 真按清单放的话还可能再改。
4. 容差曲线：判据 D 的中心距离下限从 5 cm 到 30 cm，各组建对的个数。
5. Checklist 没配上标注的实例按类别和大小分。

用法：PYTHONPATH=src .runtime/venv/bin/python scripts/paper/loss_analysis.py
输出 results/test_opus_6rooms/loss_analysis.json（同时打印）
"""
import collections
import copy
import json
from pathlib import Path

import numpy as np

from smallobj import align, boxes, evaluate, inventory, score

PROJ = Path(__file__).resolve().parents[2]
ROOMS = ["42897538", "42898849", "42899617", "42899712", "42899729", "44358442"]
SMALL = ("XS", "S")
OUT = PROJ / "results" / "test_opus_6rooms"
ARMS = {"A0": ("A0-claude", "0"), "A1": ("A1-claude", "0"), "A2": ("A2-claude", "0"), "A5": ("A5-claude", "0"), "A5s1": ("A5-claude", "1")}
FLOORS = [0.05, 0.075, 0.10, 0.15, 0.20, 0.30]


def small_correct(rows, key="D"):
    return sum(r[key] == "correct" for r in rows if r["bin"] in SMALL)


def load_room(sid, th):
    P, scene = PROJ / "perception" / sid, PROJ / "scenes" / sid
    gts = boxes.load(scene / "gt" / "boxes.json")
    tf = align.pipeline_to_gt(P / "bundle", scene, with_scale=True)
    to_gt = lambda recs: [align.apply(r, tf["s"], tf["R"], tf["t"]) for r in recs]
    lists = {"boxer": to_gt(inventory.load(P / "inventory.json")), "checklist": to_gt(inventory.load(P / "inventory_v2_list.json"))}
    preds = {}
    for name, (arm, seed) in ARMS.items():
        run = PROJ / "runs" / arm / sid / seed
        preds[name] = score.prepare_predictions(boxes.load(run / "export" / "objects.json"), tf, th)
    dec = {name: json.loads((PROJ / "runs" / "A5-claude" / sid / seed / "inventory_decisions.json").read_text()) for name, seed in (("A5", "0"), ("A5s1", "1"))}
    return gts, lists, preds, dec


def fate(gts, entries, preds, decisions, th):
    """清单框过判据的小目标 → 在 agent 场景里的去向。"""
    box_rows = {r["gt_id"]: r for r in evaluate.outcomes(entries, gts, th)}
    run_rows = {r["gt_id"]: r for r in evaluate.outcomes(preds, gts, th)}
    pred_ids = {p["object_id"] for p in preds}
    out = collections.Counter()
    for gid, b in box_rows.items():
        if b["bin"] not in SMALL:
            continue
        r = run_rows[gid]
        if b["D"] != "correct":
            if r["D"] == "correct":
                out["agent correct, box not correct"] += 1
            continue
        d = decisions.get(b["pred_id"], {})
        action, inst = d.get("action", "no decision"), d.get("object_id")
        if r["D"] == "correct":
            out["kept correct"] += 1
        elif r["D"] == "misplaced":
            same = action == "built" and inst == r.get("pred_id")
            out["misplaced: built from this entry, then moved or resized" if same else f"misplaced: matched by another instance (entry {action})"] += 1
        else:
            if action == "built":
                out["no match: entry built, instance " + ("matched elsewhere or too far" if inst in pred_ids else "not in the scored scene")] += 1
            else:
                out[f"no match: entry marked {action}"] += 1
    return out


def displacement(entries, preds, decisions):
    """每条"建了"的条目：实例中心离清单框中心多远、最长边之比。"""
    by_e, by_p = {e["object_id"]: e for e in entries}, {p["object_id"]: p for p in preds}
    rows = []
    for item, d in decisions.items():
        if d.get("action") == "built" and item in by_e and d.get("object_id") in by_p:
            e, p = by_e[item], by_p[d["object_id"]]
            rows.append((float(np.linalg.norm(np.subtract(e["center"], p["center"]))), max(p["size"]) / max(e["size"]), max(e["size"])))
    return rows


def anchored(entries, preds, decisions, mode="box"):
    """反事实：每个"建了"的实例换成它那条清单条目的框（mode="center" 只换中心，保留 agent 的尺寸）。"""
    by_e = {e["object_id"]: e for e in entries}
    owner = {d["object_id"]: item for item, d in decisions.items() if d.get("action") == "built" and item in by_e}
    out = []
    for p in preds:
        q = copy.deepcopy(p)
        if p["object_id"] in owner:
            e = by_e[owner[p["object_id"]]]
            q["center"] = list(e["center"])
            if mode == "box":
                q["size"], q["yaw"] = list(e["size"]), e["yaw"]
        out.append(q)
    return out


def main():
    th = json.loads((PROJ / "configs" / "thresholds.json").read_text())
    res = {"fate": {}, "displacement": {}, "counterfactual": {}, "tolerance": {}, "unmatched": {}}
    fates = {"A5": collections.Counter(), "A5s1": collections.Counter()}
    disp = {"A5": [], "A5s1": []}
    cf = collections.defaultdict(lambda: collections.Counter())
    tol = {k: collections.Counter() for k in list(ARMS) + ["boxer", "checklist"]}
    unm_cat, unm_bin, unm_src = collections.Counter(), collections.Counter(), collections.Counter()
    for sid in ROOMS:
        gts, lists, preds, dec = load_room(sid, th)
        for run in ("A5", "A5s1"):
            fates[run] += fate(gts, lists["checklist"], preds[run], dec[run], th)
            disp[run] += displacement(lists["checklist"], preds[run], dec[run])
            for key in ("D", "I"):
                cf[run][f"as run, {key}"] += small_correct(evaluate.outcomes(preds[run], gts, th), key)
                cf[run][f"built instances at their entry box, {key}"] += small_correct(evaluate.outcomes(anchored(lists["checklist"], preds[run], dec[run]), gts, th), key)
                cf[run][f"built instances at their entry center, own size, {key}"] += small_correct(evaluate.outcomes(anchored(lists["checklist"], preds[run], dec[run], "center"), gts, th), key)
                cf[run][f"checklist boxes alone, {key}"] += small_correct(evaluate.outcomes(lists["checklist"], gts, th), key)
        for f in FLOORS:
            t2 = dict(th, strict_floor_m=f)
            for name in ARMS:
                tol[name][f] += small_correct(evaluate.outcomes(preds[name], gts, t2))
            for name in ("boxer", "checklist"):
                tol[name][f] += small_correct(evaluate.outcomes(lists[name], gts, t2))
        # Checklist 第一遍里没配上任何标注的实例
        rows = evaluate.outcomes(preds["A5"], gts, th)
        used = {r["pred_id"] for r in rows if r.get("pred_id")}
        built = {d["object_id"] for d in dec["A5"].values() if d.get("action") == "built"}
        for p in preds["A5"]:
            if p["object_id"] not in used:
                unm_cat[str(p.get("category", "")).split("/")[-1].lower() or "?"] += 1
                unm_bin[evaluate.size_bin(p, th["bin_edges_m"])] += 1
                unm_src["from a built checklist entry" if p["object_id"] in built else "no checklist entry"] += 1
    for run in fates:
        res["fate"][run] = dict(fates[run].most_common())
        d = np.array(disp[run])
        small = d[d[:, 2] < 0.5]
        res["displacement"][run] = {"built entries with a scored instance": len(d), "of them entries under 50 cm": len(small),
                                    "median center shift, entries under 50 cm (cm)": round(100 * float(np.median(small[:, 0])), 1),
                                    "share shifted more than 10 cm": round(float((small[:, 0] > 0.10).mean()), 3),
                                    "share shifted more than 20 cm": round(float((small[:, 0] > 0.20).mean()), 3),
                                    "share with longest side changed by more than a third": round(float(((small[:, 1] < 0.67) | (small[:, 1] > 1.5)).mean()), 3)}
        res["counterfactual"][run] = dict(cf[run])
    res["tolerance"] = {k: {f"{int(round(f * 1000)) / 10:g} cm": v[f] for f in FLOORS} for k, v in tol.items()}
    res["unmatched"] = {"total": sum(unm_bin.values()), "by size": dict(unm_bin), "by origin": dict(unm_src), "top categories": dict(unm_cat.most_common(25))}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "loss_analysis.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
