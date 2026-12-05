"""Tier B: VRM character in a toon scene template, driven by timeline.json. Renders PNG frames.

    Blender -b -P scripts/blender/tier_b_render.py -- --scene assets/scenes/balcony.blend \
        --vrm assets/vrm/samples/Seed-san.vrm --timeline work/<id>/timeline.json --out work/<id>/tierb \
        [--frames 1-1400] [--percent 100]

Timeline keys used: fps, mouth[], emotion[], blinks{frame: half|closed}, gestures[[type, s, e]],
emphasis[] (seconds). Gestures: wink, fan, lean, hip.
Works with any VRM 1.0 (Seed-san sample now, a custom .vrm later). Uses the official
VRM add-on's humanoid map and expression presets, so bone/shape names are not hard-coded.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
A = dict(zip(argv[::2], argv[1::2]))
SCENE, VRM, TL, OUT = A["--scene"], A["--vrm"], Path(A["--timeline"]), Path(A["--out"])
PCT = int(A.get("--percent", 100))
OUT.mkdir(parents=True, exist_ok=True)
tl = json.loads(TL.read_text())
fps, n = tl["fps"], len(tl["mouth"])
f0, f1 = 1, n
if "--frames" in A:
    f0, f1 = map(int, A["--frames"].split("-"))

bpy.ops.wm.open_mainfile(filepath=str(Path(SCENE).resolve()))
bpy.ops.import_scene.vrm(filepath=str(Path(VRM).resolve()))
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
ext = arm.data.vrm_addon_extension
for o in bpy.data.objects:  # spring-bone colliders etc. never render
    if o.type == "EMPTY" and "Collider" in o.name:
        o.hide_render = True
try:
    ext.spring_bone1.enable_animation = True  # hair/cloth sway
except Exception:
    pass

HB = ext.vrm1.humanoid.human_bones
def bone(key):
    b = getattr(HB, key, None)
    name = b.node.bone_name if b else ""
    return arm.pose.bones.get(name) if name else None

P = {k: bone(k) for k in ("hips", "spine", "chest", "upper_chest", "neck", "head", "left_upper_arm",
                          "left_lower_arm", "left_hand", "right_upper_arm", "right_lower_arm", "right_hand")}
for pb in P.values():
    if pb:
        pb.rotation_mode = "QUATERNION"


def world_rot(pb, axis, deg):
    """Local quaternion equal to a rotation of `deg` about a WORLD axis, for this bone at rest."""
    r = pb.bone.matrix_local.to_quaternion()
    w = Quaternion(Vector(axis), math.radians(deg))
    return r.inverted() @ w @ r


def key(pb, q, frame):
    if pb:
        pb.rotation_quaternion = q
        pb.keyframe_insert("rotation_quaternion", frame=frame)


# ---------------------------------------------------------------- framing from the model itself
bpy.context.view_layer.update()
head_z = (arm.matrix_world @ P["head"].bone.head_local).z
face_z = head_z + 0.09
cam = bpy.data.objects["CAM"]
cam.data.lens = 50
span = 0.95                          # metres of body visible top to bottom (waist-up)
dist = (span / 2) / math.tan(math.atan(18 / 50))
cam_z = face_z - 0.02                # face lands just above centre (HUD above, dialog below)
cam.rotation_euler = (math.radians(90), 0, 0)
cam.animation_data_clear()
cam.location = (0, -dist, cam_z); cam.keyframe_insert("location", frame=1)
cam.location = (0, -dist * 0.88, cam_z + 0.01); cam.keyframe_insert("location", frame=n)  # slow push-in
for fc in cam.animation_data.action.fcurves if cam.animation_data.action and hasattr(cam.animation_data.action, "fcurves") else []:
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"

# ---------------------------------------------------------------- props: magnolia + lace fan
def toon_mat(name, color, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial")
    d = nt.nodes.new("ShaderNodeBsdfDiffuse"); s = nt.nodes.new("ShaderNodeShaderToRGB")
    r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "CONSTANT"
    r.color_ramp.elements[0].color = (*[c * .5 for c in color], 1); r.color_ramp.elements[1].position = .3
    r.color_ramp.elements[1].color = (*color, 1); e = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(d.outputs[0], s.inputs[0]); nt.links.new(s.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], out.inputs[0])
    return m


def parent_to_bone(o, pb, loc, rot=(0, 0, 0)):
    mw = arm.matrix_world @ pb.bone.matrix_local
    o.parent = arm; o.parent_type = "BONE"; o.parent_bone = pb.name
    bpy.context.view_layer.update()
    o.matrix_world = Matrix.Translation(mw.to_translation() + Vector(loc)) @ Euler(rot).to_matrix().to_4x4()


cream, leaf, lace, crimson = toon_mat("petal", (.92, .86, .72)), toon_mat("leaf", (.08, .2, .1)), \
    toon_mat("lace", (.02, .012, .02)), toon_mat("trim", (.4, .01, .04))
bpy.ops.object.empty_add(location=(0, 0, 0)); mag = bpy.context.object; mag.name = "MAGNOLIA"
for k in range(6):
    a = 2 * math.pi * k / 6
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.028, location=(.024 * math.cos(a), 0, .024 * math.sin(a)))
    p = bpy.context.object; p.scale = (1, .35, 1); p.data.materials.append(cream); p.parent = mag
for k in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.03, location=(.05 * k, .01, -.02))
    l = bpy.context.object; l.scale = (1.4, .25, .5); l.data.materials.append(leaf); l.parent = mag
parent_to_bone(mag, P["head"], (.075, -.04, .17))

bpy.ops.object.empty_add(location=(0, 0, 0)); fan = bpy.context.object; fan.name = "FAN"
for k in range(13):  # 13 lace ribs fanned through 150 degrees
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, .09))
    rib = bpy.context.object; rib.scale = (.022, .002, .18); rib.data.materials.append(lace if k % 3 else crimson)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    rib.parent = fan; rib.rotation_euler = (0, math.radians(-75 + k * 12.5), 0)
hand = P["right_hand"]
parent_to_bone(fan, hand, (-.03, -.03, .02), (math.radians(90), 0, 0))


def fan_open(v, frame):
    for i, rib in enumerate(c for c in fan.children):
        rib.rotation_euler = (0, math.radians((-75 + i * 12.5) * (0.12 + 0.88 * v)), 0)
        rib.keyframe_insert("rotation_euler", frame=frame)

# ---------------------------------------------------------------- base pose (out of T-pose)
def pose_frame(f, sway, tilt, lean, flick, hip):
    t = f / fps
    # arms: left hand to hip, right hand up holding the fan in front of the chest
    key(P["left_upper_arm"], world_rot(P["left_upper_arm"], (0, 1, 0), 62 + 6 * hip) @
        world_rot(P["left_upper_arm"], (0, 0, 1), 18), f)
    key(P["left_lower_arm"], world_rot(P["left_lower_arm"], (0, 0, 1), 70 * hip + 25), f)
    key(P["right_upper_arm"], world_rot(P["right_upper_arm"], (0, 1, 0), -68) @
        world_rot(P["right_upper_arm"], (0, 0, 1), 25), f)
    key(P["right_lower_arm"], world_rot(P["right_lower_arm"], (0, 0, 1), -105 - 20 * flick), f)
    key(P["right_hand"], world_rot(P["right_hand"], (1, 0, 0), 25 * math.sin(flick * math.pi)), f)
    # torso sway, lean toward camera, head tilt on emphasis
    key(P["spine"], world_rot(P["spine"], (0, 1, 0), 2.0 * sway) @ world_rot(P["spine"], (1, 0, 0), 9 * lean), f)
    key(P["chest"], world_rot(P["chest"], (0, 0, 1), 3 * math.sin(t * .7)), f)
    key(P["neck"], world_rot(P["neck"], (1, 0, 0), -3 * lean), f)
    key(P["head"], world_rot(P["head"], (0, 1, 0), 7 * tilt + 2 * math.sin(t * 1.1)) @
        world_rot(P["head"], (1, 0, 0), 2 * math.sin(t * .8)), f)


def env(spans, t, a=.2, r=.35):
    v = 0.0
    for s, e in spans:
        if s - a <= t <= e + r:
            v = max(v, min(1, (t - s + a) / a) if t < s else (1 - (t - e) / r if t > e else 1))
    return max(0.0, v)


G = {g: [(s, e) for (k, s, e) in tl.get("gestures", []) if k == g] for g in ("wink", "fan", "lean", "hip")}
emph = tl.get("emphasis", [])
blinks = {int(k): v for k, v in tl.get("blinks", {}).items()}
X = ext.vrm1.expressions.preset
MOUTH = {"A": ("aa", .9), "E": ("ee", .7), "O": ("oh", .85), "M": (None, 0), "rest": (None, 0)}
EMO = {"smug": {"relaxed": .7}, "sweet": {"happy": .75}, "scandalized": {"surprised": .85},
       "angry": {"angry": .65, "happy": .25}, "jealous": {"sad": .4, "angry": .3}, "neutral": {}}
EXPR = ["aa", "ee", "ih", "oh", "ou", "relaxed", "happy", "surprised", "angry", "sad", "blink", "blink_right"]

step = 2  # key every 2nd frame for body; every frame for face
for f in range(f0, f1 + 1):
    t = (f - 1) / fps
    idx = min(n - 1, f - 1)
    want = {k: 0.0 for k in EXPR}
    m, mv = MOUTH[tl["mouth"][idx]]
    if m:
        want[m] = mv
    for k, v in EMO.get(tl["emotion"][idx], {}).items():
        want[k] = v * (0.6 if m else 1.0)  # ease emotion while talking so visemes read
    b = blinks.get(idx)
    if b:
        want["blink"] = 1.0 if b == "closed" else .55
    w = env(G["wink"], t, .08, .12)
    if w:  # eye-closing emotions would hide the wink, so fade them out while winking
        for k in ("happy", "relaxed", "blink"):
            want[k] *= (1 - w)
        want["blink_right"] = w
    for k, v in want.items():
        e = getattr(X, k)
        e.preview = v
        e.keyframe_insert("preview", frame=f)
    if (f - f0) % step == 0 or f == f1:
        tilt = 0.0
        for s in emph:
            dt = t - s
            if 0 <= dt < .7:
                tilt = max(tilt, math.sin(min(1, dt / .15) * math.pi / 2) * (1 - max(0, dt - .15) / .55))
        pose_frame(f, math.sin(t * 2 * math.pi / 4.2), tilt, env(G["lean"], t, .4, .5),
                   env(G["fan"], t, .1, .3), env(G["hip"], t, .3, .4))
        fan_open(max(.15, env(G["fan"], t, .12, .4)), f)

sc = bpy.context.scene
sc.frame_start, sc.frame_end = f0, f1
sc.render.resolution_percentage = PCT
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
try:
    sc.eevee.taa_render_samples = 16
except Exception:
    pass
sc.render.filepath = str(OUT / "f_")
bpy.ops.render.render(animation=True)
print("TIERB DONE", f0, f1, "->", OUT)
