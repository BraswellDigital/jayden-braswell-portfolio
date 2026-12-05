"""Tier B: render a VRoid .vrm in Blender, headless, driven by the same timeline.json as Tier A.

STATUS: written, NOT yet run. Blender and a custom .vrm are needed first.

Setup (once):
  brew install --cask blender
  In Blender: Edit > Preferences > Get Extensions > search "VRM" > install
  "VRM format" (official Blender Extensions platform). Then quit Blender.

Run (after a Tier A render has produced work/<id>/timeline.json and mix.wav):
  blender -b -P scripts/tier_b_vrm.py -- --vrm assets/vrm/character.vrm \
      --timeline work/01_emergency_fund/timeline.json --out work/01_emergency_fund/tierb_frames/
  Next build step (NOT done yet): let render.py take these transparent RGBA frames
  in place of the PNG rig, so the background, HUD, captions and audio stay identical.

VRoid exports these face shape keys (VRM 0.x naming); VRM 1.0 exports use expression
presets aa/ih/ou/ee/oh/blink/happy/angry/sad/relaxed, which the add-on maps for us.
"""
import json
import math
import sys
from pathlib import Path

import bpy  # noqa: provided by Blender

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
args = dict(zip(argv[::2], argv[1::2]))
VRM, TL, OUT = Path(args["--vrm"]), Path(args["--timeline"]), Path(args["--out"])
OUT.mkdir(parents=True, exist_ok=True)
tl = json.loads(TL.read_text())
fps, n = tl["fps"], len(tl["mouth"])

# viseme -> candidate shape-key names (VRoid 0.x first, generic fallbacks after)
VISEME = {"A": ["Fcl_MTH_A", "A", "aa"], "E": ["Fcl_MTH_E", "Fcl_MTH_I", "E", "ee"],
          "O": ["Fcl_MTH_O", "Fcl_MTH_U", "O", "oh"], "M": [], "rest": []}
EMOTION = {"smug": ["Fcl_ALL_Fun", "relaxed"], "sweet": ["Fcl_ALL_Joy", "happy"],
           "jealous": ["Fcl_ALL_Sorrow", "sad"], "angry": ["Fcl_ALL_Angry", "angry"], "neutral": []}
BLINK = ["Fcl_EYE_Close", "blink"]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.vrm(filepath=str(VRM))
face = max((o for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys),
           key=lambda o: len(o.data.shape_keys.key_blocks))
keys = face.data.shape_keys.key_blocks


def kb(cands):
    for c in cands:
        if c in keys:
            return keys[c]
    return None


all_targets = {k for v in list(VISEME.values()) + list(EMOTION.values()) + [BLINK] for k in v}
for f in range(n):
    frame = f + 1
    want = {}
    m = kb(VISEME[tl["mouth"][f]])
    if m:
        want[m.name] = 0.85
    e = kb(EMOTION.get(tl["emotion"][f], []))
    if e:
        want[e.name] = 0.6
    blink_phase = (f % int(fps * 3.7))
    if blink_phase in (0, 1, 2):
        b = kb(BLINK)
        if b:
            want[b.name] = 1.0 if blink_phase == 1 else 0.5
    for name in all_targets:
        if name in keys:
            keys[name].value = want.get(name, 0.0)
            keys[name].keyframe_insert("value", frame=frame)

# idle: gentle sway on the armature's spine/head bones if present
arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
if arm:
    for bone_name in ("J_Bip_C_Head", "head", "J_Bip_C_Spine", "spine"):
        pb = arm.pose.bones.get(bone_name)
        if not pb:
            continue
        pb.rotation_mode = "XYZ"
        for f in range(0, n, 6):
            t = f / fps
            pb.rotation_euler = (0.02 * math.sin(t * 1.3), 0.03 * math.sin(t * 0.9), 0.025 * math.sin(t * 1.6))
            pb.keyframe_insert("rotation_euler", frame=f + 1)

# camera: bust shot with slow push-in
head_z = 1.45
cam_data = bpy.data.cameras.new("cam"); cam_data.lens = 50
cam = bpy.data.objects.new("cam", cam_data); bpy.context.scene.collection.objects.link(cam)
cam.rotation_euler = (math.radians(90), 0, 0)
cam.location = (0, -1.6, head_z - 0.08); cam.keyframe_insert("location", frame=1)
cam.location = (0, -1.25, head_z - 0.05); cam.keyframe_insert("location", frame=n)
bpy.context.scene.camera = cam
light = bpy.data.objects.new("key", bpy.data.lights.new("key", "AREA"))
light.data.energy = 400; light.location = (1.2, -1.5, 2.2)
bpy.context.scene.collection.objects.link(light)

sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y, sc.render.fps = 1080, 1920, fps
sc.render.film_transparent = True  # composite over our own background plate + HUD later
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.frame_start, sc.frame_end = 1, n
sc.render.filepath = str(OUT / "f_")
bpy.ops.render.render(animation=True)
print("Tier B frames ->", OUT)
