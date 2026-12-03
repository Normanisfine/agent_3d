import numpy as np
from agen3d.multiagent.aha.object_evidence import preserve_small_contours


def test_tiny_and_line_silhouettes_survive_without_inventing_pixels():
    mask = np.zeros((12, 12), bool)
    mask[2, 3] = True
    mask[7, 4:7] = True
    paths = preserve_small_contours(mask)
    assert len(paths) == 4
    assert {(p[0][1], p[0][0]) for p in paths} == set(zip(*np.nonzero(mask)))
    assert all(len(p) == 4 for p in paths)


def test_empty_projection_remains_empty():
    assert preserve_small_contours(np.zeros((8, 8), bool)) == []


def test_target_selection_preserves_source_and_remaps_components(tmp_path):
    import json, hashlib
    from agen3d.multiagent.aha.object_evidence import select_geometry
    geometry, metadata = tmp_path/'model.npz', tmp_path/'model.json'
    np.savez(geometry, vertices=np.zeros((6, 3)), faces=np.array([[0, 1, 2], [3, 4, 5]]),
             face_object_id=np.array([0, 1]))
    metadata.write_text(json.dumps({'object_groups': [{'id': 'wall'}, {'id': 'chair'}],
        'object_names': ['wall mesh', 'chair mesh'], 'source_scene_sha256': 'scene'}))
    before = geometry.read_bytes(), metadata.read_bytes()
    selected, meta = select_geometry(geometry, metadata, ['chair'])
    data = np.load(selected)
    assert data['faces'].tolist() == [[3, 4, 5]]
    assert data['face_object_id'].tolist() == [0]
    record = json.loads(meta.read_text())
    assert record['object_groups'] == [{'id': 'chair'}]
    assert record['geometry_sha256'] == hashlib.sha256(selected.read_bytes()).hexdigest()
    assert (geometry.read_bytes(), metadata.read_bytes()) == before
