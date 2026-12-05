"""Evan-style exhaustive detector checklist; no ground-truth inputs."""
import json
from pathlib import Path

POLICY = """Handle EVERY checklist item in inventory_decisions. A real separate object: action=built,
object_id=its unique assigned semantic root. Duplicate: action=duplicate and object_id of the
same planned physical object. Part: action=part and object_id of its planned parent object.
Absent/false detection: action=skipped with a source-based reason. Duplicate/part also require
an explanation. Build separate instances for books, bottles and objects in piles. Use the
listed center, size and yaw in the prepared room coordinates as initial placement evidence;
source views override incorrect detector boxes. Include relevant checklist geometry in task
instructions. Still build visible objects missed by the detector. 'built' in the plan is an
intention, not evidence of construction; final inventory is audited separately."""

def items(path):
    rows = json.loads(Path(path).read_text())
    ids = [r['item_id'] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate checklist IDs')
    return rows

def validate_plan(plan, path):
    expected = {r['item_id'] for r in items(path)}
    if set(plan.inventory_decisions) != expected:
        raise ValueError('Checklist requires exactly one decision for every item')
    owned = [o for t in plan.tasks for o in t.object_ids]
    if len(owned) != len(set(owned)):
        raise ValueError('Checklist object IDs must have a single task owner')
    built = []
    for key, d in plan.inventory_decisions.items():
        if d.action == 'skipped':
            if not d.reason.strip() or d.object_id:
                raise ValueError('Skipped item requires a reason and no object_id: '+key)
        else:
            if d.object_id not in owned:
                raise ValueError('Checklist target must be owned by a task: '+key)
            if d.action == 'built':
                built.append(d.object_id)
            elif not d.reason.strip():
                raise ValueError('Duplicate/part requires explanation: '+key)
    if len(built) != len(set(built)):
        raise ValueError('Separate built checklist items cannot share a root')

def context(config, task=None, output=None):
    path = getattr(config, 'checklist_path', None)
    if not path:
        return {}, {}
    rows = items(path)
    if task is not None:
        plan_path = next((Path(config.output)/n for n in ('plan.json','construction-plan.json')
                          if (Path(config.output)/n).exists()), None)
        if plan_path:
            decisions = json.loads(plan_path.read_text())['inventory_decisions']
            ids = set(task['object_ids'])
            rows = [r for r in rows if decisions[r['item_id']].get('object_id') in ids]
    crops = {"checklist_"+r['item_id']:str(Path(path).parent/'inventory_crops'/ (r['item_id']+'.jpg')) for r in rows}
    crops = {k:v for k,v in crops.items() if Path(v).is_file()}
    if task is None and crops:
        from PIL import Image, ImageDraw
        sheets = {}
        entries = list(crops.items())
        for start in range(0, len(entries), 16):
            batch = entries[start:start+16]
            sheet = Image.new('RGB', (800, 180*((len(batch)+3)//4)), 'white')
            draw = ImageDraw.Draw(sheet)
            for i, (key, filename) in enumerate(batch):
                x,y=(i%4)*200,(i//4)*180
                with Image.open(filename) as im:
                    im.thumbnail((196,150));sheet.paste(im,(x,y+24))
                draw.text((x,y+3),key.removeprefix('checklist_'),fill='black')
            target=Path(output)/f'checklist-sheet-{start//16}.jpg'
            sheet.save(target,quality=90)
            sheets[f'checklist_sheet_{start//16}']=str(target)
        crops=sheets
    return {'checklist_policy': POLICY, 'checklist_items': rows}, crops

def audit(runtime):
    """Resolve planned decisions against committed roots, retaining defect status."""
    if not getattr(getattr(runtime, 'c', None), 'checklist_path', None):
        return
    plan_path = next((Path(runtime.c.output)/n for n in ('plan.json','construction-plan.json')
                      if (Path(runtime.c.output)/n).exists()), None)
    if plan_path is None:
        return
    plan = json.loads(plan_path.read_text())
    objects = runtime.inventory.get('objects', {})
    owners = {o:t['task_id'] for t in plan['tasks'] for o in t['object_ids']}
    decisions = {}
    for key, intent in plan['inventory_decisions'].items():
        row = dict(intent)
        oid = row.get('object_id')
        if row['action'] != 'skipped':
            result = runtime.results.get(owners[oid], {})
            present = oid in objects and result.get('status') == 'candidate_committed'
            row.update(planned_action=row['action'], present_in_delivery=present,
                       task_id=owners[oid], retained_with_defects=bool(result.get('retained_after_failure')))
            if not present:
                row['action'] = 'unbuilt'
                row['reason'] = 'Planned target is absent from committed inventory'
        decisions[key] = row
    (runtime.output/'inventory_decisions.json').write_text(json.dumps(decisions,indent=2)+'\n')
