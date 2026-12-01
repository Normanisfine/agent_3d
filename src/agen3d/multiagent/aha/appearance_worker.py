"""Render authored lighting in preserved source cameras inside Blender isolation."""
import json
import sys
from pathlib import Path
import bpy

request = json.loads(Path(sys.argv[sys.argv.index('--') + 1]).read_text())
bpy.ops.wm.open_mainfile(filepath='/work/input.blend', load_ui=False)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 16
scene.cycles.use_denoising = True
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
for name, size in request['views'].items():
    camera = scene.objects.get(name)
    if camera is None or camera.type != 'CAMERA':
        raise ValueError('Missing preserved source camera: ' + name)
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = size
    ratio = camera.get('pixel_aspect_ratio', 1.)
    scene.render.pixel_aspect_x = max(1., 1./ratio)
    scene.render.pixel_aspect_y = max(1., ratio)
    scene.render.filepath = '/work/' + name + '_appearance.png'
    bpy.ops.render.render(write_still=True)
