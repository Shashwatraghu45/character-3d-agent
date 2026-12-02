"""Blender smoke test: create a cube, save a .blend, render a PNG.

Run: blender --background --factory-startup --python smoke_test.py -- <output-dir>
"""
import sys
from pathlib import Path

import bpy

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out_dir = Path(args[0] if args else ".").resolve()
out_dir.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cube_add()

bpy.ops.object.light_add(type="SUN", location=(3, -3, 5))
bpy.ops.object.camera_add(location=(4, -4, 3), rotation=(1.1, 0, 0.8))
bpy.context.scene.camera = bpy.context.object

scene = bpy.context.scene
scene.render.resolution_x = 320
scene.render.resolution_y = 240
scene.render.filepath = str(out_dir / "smoke.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out_dir / "smoke.blend"))
print("SMOKE TEST DONE")
