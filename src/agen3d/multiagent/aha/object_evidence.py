"""Native object evidence with faithful pixel-cell contours for tiny silhouettes.

Reuse AHA's projection, image generation and provenance checks. A surviving
raster sample is evidence of projection, never proof of source-object identity.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path


def preserve_small_contours(mask, epsilon=1.):
    import cv2
    import numpy as np
    raw, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    result = []
    for contour in raw:
        points = cv2.approxPolyDP(contour, epsilon, True).reshape(-1, 2)
        if cv2.contourArea(contour) >= 3 and len(points) >= 3:
            result.append((points + .5).tolist())
        else:
            # Preserve the actual occupied cells, including one-pixel and line
            # components. Do not enlarge the scene geometry or invent a bbox.
            component = np.zeros(mask.shape, np.uint8)
            cv2.drawContours(component, [contour], -1, 1, cv2.FILLED)
            yy, xx = np.nonzero(component & mask.astype(np.uint8))
            result.extend([ [int(x), int(y)], [int(x)+1, int(y)],
                             [int(x)+1, int(y)+1], [int(x), int(y)+1] ]
                          for y, x in zip(yy, xx))
    return result


def select_geometry(geometry, metadata, target_object_ids):
    """Select silhouette targets only; full-scene inspection remains unchanged."""
    import hashlib
    import numpy as np
    geometry, metadata = Path(geometry), Path(metadata)
    record = json.loads(metadata.read_text())
    selected = [i for i, group in enumerate(record['object_groups'])
                if group['id'] in set(target_object_ids)]
    if not selected:
        # Non-mesh lighting is handled by the shaded appearance evidence path.
        return geometry, metadata
    with np.load(geometry, allow_pickle=False) as data:
        mask = np.isin(data['face_object_id'], selected)
        mapping = {old: new for new, old in enumerate(selected)}
        arrays = dict(vertices=data['vertices'], faces=data['faces'][mask],
                      face_object_id=np.array([mapping[int(i)] for i in data['face_object_id'][mask]]))
    target_geometry = geometry.with_name('target-model.npz')
    target_metadata = metadata.with_name('target-model.json')
    np.savez(target_geometry, **arrays)
    record.update(object_groups=[record['object_groups'][i] for i in selected],
                  object_names=[record['object_names'][i] for i in selected],
                  triangles=len(arrays['faces']),
                  geometry_sha256=hashlib.sha256(target_geometry.read_bytes()).hexdigest(),
                  target_object_ids=list(target_object_ids),
                  full_scene_metadata=str(metadata))
    target_metadata.write_text(json.dumps(record, indent=2))
    return target_geometry, target_metadata


def generate(spec, out, *, blender, tools_root, threads=2, target_object_ids=None):
    out, tools_root = Path(out), Path(tools_root)
    config = json.loads(Path(spec['config']).read_text())
    cmd = [blender, '-b', spec['source_scene'], '--disable-autoexec', '-t', str(threads),
           '--python-exit-code', '1', '--python', str(tools_root / 'export_model.py'),
           '--', '--cameras', spec['cameras'], '--out', str(out / 'export'),
           '--frame', str(config.get('model_frame', 1))]
    for name in config.get('exclude_objects', []):
        cmd += ['--exclude', name]
    with (out / 'object_generation.log').open('w') as log:
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
    sys.path.insert(0, str(tools_root.parent.parent))
    from tools.layout_inspection import object_outline, agent_review
    original = object_outline.contours
    object_outline.contours = preserve_small_contours
    try:
        geometry, metadata = out/'export/model.npz', out/'export/model.json'
        if target_object_ids:
            selected_geometry, selected_metadata = select_geometry(geometry, metadata,
                sorted(set(target_object_ids) | set(spec.get('required_object_ids', []))))
            if selected_geometry != geometry:
                # Native packet verification binds these canonical filenames.
                # Preserve the complete export separately and label the subset.
                shutil.copy2(geometry, geometry.with_name('full-model.npz'))
                shutil.copy2(metadata, metadata.with_name('full-model.json'))
                record = json.loads(selected_metadata.read_text())
                record['full_scene_metadata'] = str(metadata.with_name('full-model.json'))
                metadata.write_text(json.dumps(record, indent=2))
                shutil.copy2(selected_geometry, geometry)
        object_outline.run(geometry, metadata,
                           out/'inspection', out/'outlines', threads=threads)
    finally:
        object_outline.contours = original
    # Correct the native implementation's default filtering disclosure and bind
    # the amended metadata before the native agent_review hashes it.
    path = out/'outlines/objects.json'
    report = json.loads(path.read_text())
    report['limits'] = [s for s in report['limits'] if '3 square pixels' not in s]
    report['limits'].append('Tiny contours retain occupied pixel-cell footprints; subpixel shape and source identity remain unresolved.')
    report['contour_implementation'] = str(Path(__file__).resolve())
    path.write_text(json.dumps(report, indent=2))
    agent_review.create(path, out/'objects', all_objects=True)
