"""Reopen the prototype scenes and prepare their default viewport."""
from pathlib import Path

import bpy

root = Path(__file__).resolve().parent
models = sorted((root / "scenes").glob("*.blend"))
assert len(models) == 16
bpy.context.preferences.filepaths.save_version = 0
for path in models:
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=True)
    scene = bpy.context.scene
    rigs = [obj for obj in scene.objects if obj.type == "ARMATURE"]
    assert scene.camera is not None
    assert len(rigs) == 1
    assert rigs[0].animation_data.action.name.endswith("|Walk"), path
    assert rigs[0].animation_data.action.frame_range[1] > 0
    for obj in scene.objects:
        if obj.hide_render or obj.name == "Ground shadow":
            obj.hide_set(True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
print(f"Verified rig and walk action in all {len(models)} Blender scenes.")
