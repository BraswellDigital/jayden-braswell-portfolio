"""Build the 3 toon-shaded Delphine scene templates (owned, made from code).

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P scripts/blender/build_scenes.py

Writes assets/scenes/{balcony,bayou,parlor}.blend and a *_preview.png still for each.
Convention: character stands at the origin facing -Y; camera named "CAM" looks +Y.
Objects named CHAR_SLOT mark where the VRM goes. Animated props (lamp flicker,
clock pendulum) are keyframed/driven so they move during renders.
"""
import math
import random
from pathlib import Path

import bpy

ROOT = Path(bpy.path.abspath("//")) if bpy.data.filepath else Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "scenes"
OUT.mkdir(parents=True, exist_ok=True)
rnd = random.Random(4)

PAL = {"black": (0.006, 0.004, 0.006), "plum": (0.08, 0.016, 0.06), "crimson": (0.36, 0.008, 0.028),
       "cream": (0.92, 0.84, 0.67), "bayou": (0.05, 0.14, 0.066), "iron": (0.015, 0.012, 0.016),
       "wood": (0.12, 0.06, 0.03), "night": (0.012, 0.012, 0.035), "gold": (0.6, 0.42, 0.12),
       "brick": (0.25, 0.08, 0.06), "water": (0.01, 0.04, 0.035), "wall": (0.18, 0.06, 0.1)}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.fps = 1080, 1920, 30
    sc.render.use_freestyle = True
    ls = sc.view_layers[0].freestyle_settings.linesets.new("outline")
    ls.linestyle.color = (0.05, 0.01, 0.04); ls.linestyle.thickness = 2.2
    sc.view_settings.view_transform = "Standard"
    return sc


def toon(name, color, shadow=0.45, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    if emit:
        e = n.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*color, 1); e.inputs["Strength"].default_value = emit
        nt.links.new(e.outputs[0], out.inputs[0]); return m
    dif = n.new("ShaderNodeBsdfDiffuse"); dif.inputs["Color"].default_value = (1, 1, 1, 1)
    s2r = n.new("ShaderNodeShaderToRGB"); ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"  # hard 2-tone cel step
    ramp.color_ramp.elements[0].color = (shadow, shadow * 0.9, shadow * 1.1, 1)
    ramp.color_ramp.elements[1].position = 0.3; ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    base = n.new("ShaderNodeRGB"); base.name = "BASE"; base.outputs[0].default_value = (*color, 1)
    mul = n.new("ShaderNodeMix"); mul.name = "MUL"; mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    em = n.new("ShaderNodeEmission")
    nt.links.new(dif.outputs[0], s2r.inputs[0]); nt.links.new(s2r.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], mul.inputs[6]); nt.links.new(base.outputs[0], mul.inputs[7])
    nt.links.new(mul.outputs[2], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
    return m


def obj(kind, loc, scale=(1, 1, 1), mat=None, rot=(0, 0, 0), name=None, **kw):
    ops = {"cube": bpy.ops.mesh.primitive_cube_add, "cyl": bpy.ops.mesh.primitive_cylinder_add,
           "plane": bpy.ops.mesh.primitive_plane_add, "sphere": bpy.ops.mesh.primitive_uv_sphere_add,
           "cone": bpy.ops.mesh.primitive_cone_add, "torus": bpy.ops.mesh.primitive_torus_add}
    ops[kind](location=loc, rotation=rot, **kw)
    o = bpy.context.object; o.scale = scale
    if name: o.name = name
    if mat: o.data.materials.append(mat)
    return o


def point(loc, energy, color=(1.0, 0.62, 0.3), radius=0.05, flicker=True):
    l = bpy.data.lights.new("lamp", "POINT"); l.energy = energy; l.color = color; l.shadow_soft_size = radius
    o = bpy.data.objects.new("lamp", l); o.location = loc; bpy.context.scene.collection.objects.link(o)
    if flicker:
        fc = l.driver_add("energy"); fc.driver.expression = f"{energy}*(1+0.08*sin(frame*0.9+{rnd.random()*6:.2f})+0.05*sin(frame*2.3))"
    return o


def world(color, strength=1.0, mist=0.0):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (*color, 1); bg.inputs[1].default_value = strength
    if mist:
        vs = w.node_tree.nodes.new("ShaderNodeVolumeScatter"); vs.inputs["Density"].default_value = mist
        w.node_tree.links.new(vs.outputs[0], w.node_tree.nodes["World Output"].inputs["Volume"])


def camera_and_slot():
    cd = bpy.data.cameras.new("CAM"); cd.lens = 35; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36
    cam = bpy.data.objects.new("CAM", cd); bpy.context.scene.collection.objects.link(cam)
    cam.location = (0, -1.55, 1.3); cam.rotation_euler = (math.radians(88), 0, 0)
    bpy.context.scene.camera = cam
    key = bpy.data.lights.new("KEY", "AREA"); key.energy = 120; key.size = 1.5; key.color = (1, 0.9, 0.85)
    k = bpy.data.objects.new("KEY", key); k.location = (-1.2, -1.6, 2.4)
    k.rotation_euler = (math.radians(55), 0, math.radians(-35)); bpy.context.scene.collection.objects.link(k)
    rim = bpy.data.lights.new("RIM", "AREA"); rim.energy = 80; rim.size = 1.0; rim.color = (0.8, 0.5, 1.0)
    r = bpy.data.objects.new("RIM", rim); r.location = (1.0, 1.2, 2.0)
    r.rotation_euler = (math.radians(-50), 0, math.radians(150)); bpy.context.scene.collection.objects.link(r)
    slot = bpy.data.objects.new("CHAR_SLOT", None); slot.location = (0, 0, 0); bpy.context.scene.collection.objects.link(slot)


def finish(name):
    sc = bpy.context.scene
    sc.render.filepath = str(OUT / f"{name}_preview.png")
    sc.render.resolution_percentage = 50
    bpy.ops.render.render(write_still=True)
    sc.render.resolution_percentage = 100
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f"{name}.blend"))


# ------------------------------------------------------------------ balcony
def balcony():
    reset(); world(PAL["night"], 1.0, mist=0.004)
    iron, cream = toon("iron", PAL["iron"]), toon("cream", PAL["cream"])
    obj("cube", (0, 0.2, -0.05), (2.5, 1.2, 0.05), toon("deck", PAL["wood"]))
    for i in range(-16, 17):  # wrought-iron railing behind her
        obj("cyl", (i * 0.15, 0.85, 0.5), (0.012, 0.012, 0.5), iron, vertices=8)
        if i % 2 == 0:
            obj("torus", (i * 0.15 + 0.075, 0.85, 0.75), (1, 1, 1), iron, rot=(math.radians(90), 0, 0),
                major_radius=0.06, minor_radius=0.008)
    obj("cube", (0, 0.85, 1.02), (2.5, 0.03, 0.025), iron)
    # facade across the street with shuttered, lit windows
    obj("cube", (0, 7, 3), (8, 0.2, 5), toon("brick", PAL["brick"]))
    lit = toon("window", (0.9, 0.5, 0.2), emit=0.9); shut = toon("shutter", PAL["bayou"])
    for x in (-3, -1.5, 0, 1.5, 3):
        for z in (1.2, 3.4):
            obj("plane", (x, 6.78, z), (0.4, 1, 0.7), lit if rnd.random() < .7 else toon("dark", PAL["plum"]),
                rot=(math.radians(90), 0, 0))
            for s in (-1, 1):
                obj("cube", (x + s * 0.55, 6.75, z), (0.13, 0.03, 0.72), shut)
    # gas lamps
    for x in (-0.75, 0.75):
        obj("cyl", (x, 1.0, 1.0), (0.02, 0.02, 1.0), iron, vertices=8)
        obj("cube", (x, 1.0, 2.1), (0.1, 0.1, 0.14), toon("flame", (1, 0.75, 0.4), emit=8))
        obj("cone", (x, 1.0, 2.3), (0.15, 0.15, 0.08), iron, vertices=4)
        point((x, 0.95, 2.1), 60)
    # hanging fern baskets
    for x in (-0.9, 0.9):
        obj("sphere", (x, 0.9, 2.4), (0.25, 0.25, 0.2), toon("fern", PAL["bayou"]))
    camera_and_slot(); finish("balcony")


# ------------------------------------------------------------------ bayou
def bayou():
    reset(); world((0.006, 0.014, 0.016), 1.0, mist=0.012)
    wood = toon("plank", PAL["wood"]); moss = toon("moss", (0.18, 0.22, 0.14))
    for i in range(-6, 7):
        obj("cube", (0, i * 0.21, -0.05), (1.0, 0.1, 0.03), wood)
    for x in (-1.0, 1.0):
        for y in (-1.2, 1.2):
            obj("cyl", (x, y, 0.3), (0.06, 0.06, 0.7), wood, vertices=10)
    obj("plane", (0, 4, -0.3), (20, 20, 1), toon("water", PAL["water"]))
    trunk, canopy = toon("trunk", (0.05, 0.04, 0.03)), toon("canopy", (0.02, 0.06, 0.035))
    for _ in range(9):  # cypress trees with Spanish moss
        x, y = rnd.uniform(-5, 5), rnd.uniform(3, 9)
        h = rnd.uniform(4, 7)
        obj("cone", (x, y, h / 2 - 0.3), (0.35, 0.35, h / 2), trunk, vertices=10)
        obj("sphere", (x, y, h), (1.6, 1.4, 0.7), canopy)
        for _ in range(6):
            obj("cone", (x + rnd.uniform(-1.2, 1.2), y + rnd.uniform(-0.6, 0.6), h - 1.0), (0.12, 0.12, 0.9), moss,
                rot=(math.radians(180), 0, 0), vertices=6)
    obj("cyl", (2.6, 12, 4.2), (1.0, 1.0, 0.01), toon("moon", (0.95, 0.92, 0.8), emit=3), rot=(math.radians(90), 0, 0))
    for x, y in ((-1.0, 1.2), (1.0, 1.2), (-1.0, -1.2)):  # lanterns on the posts
        obj("cube", (x, y, 1.1), (0.07, 0.07, 0.1), toon("lantern", (1, 0.8, 0.45), emit=6))
        point((x, y - 0.05, 1.1), 40)
    camera_and_slot(); finish("bayou")


# ------------------------------------------------------------------ parlor
def parlor():
    reset(); world((0.01, 0.006, 0.008), 1.0)
    wm = toon("wallpaper", PAL["wall"])
    nt = wm.node_tree; wave = nt.nodes.new("ShaderNodeTexWave"); wave.inputs["Scale"].default_value = 6
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*PAL["wall"], 1); mix.inputs[7].default_value = (*[c * 0.7 for c in PAL["wall"]], 1)
    nt.links.new(wave.outputs["Fac"], mix.inputs[0])
    mix.inputs[7].default_value = (*[c * 0.55 for c in PAL["wall"]], 1)
    nt.links.new(mix.outputs[2], nt.nodes["MUL"].inputs[7])
    obj("plane", (0, 2.2, 1.8), (4, 1, 2.4), wm, rot=(math.radians(90), 0, 0))
    obj("cube", (0, 2.15, 0.45), (4, 0.03, 0.45), toon("wainscot", PAL["wood"]))
    obj("plane", (0, 0.5, 0), (4, 3, 1), toon("rug", PAL["crimson"]))
    # portrait frame + drapes
    obj("cube", (-0.75, 2.12, 2.0), (0.32, 0.03, 0.4), toon("frame", PAL["gold"]))
    obj("cube", (-0.75, 2.1, 2.0), (0.27, 0.03, 0.34), toon("canvas", (0.05, 0.03, 0.04)))
    for x in (1.15, 1.45):
        obj("cube", (x, 2.05, 1.6), (0.25, 0.05, 1.6), toon("drape", PAL["crimson"]))
    # sofa back behind her
    obj("cube", (0, 1.0, 0.55), (0.9, 0.2, 0.5), toon("sofa", PAL["plum"]))
    # grandfather clock with swinging pendulum
    obj("cube", (0.8, 1.9, 1.1), (0.2, 0.15, 1.1), toon("clock", PAL["wood"]))
    obj("cyl", (0.8, 1.74, 1.8), (0.14, 0.14, 0.01), toon("clockface", PAL["cream"]), rot=(math.radians(90), 0, 0))
    piv = bpy.data.objects.new("PENDULUM_PIVOT", None); piv.location = (0.8, 1.73, 1.62)
    bpy.context.scene.collection.objects.link(piv)
    pend = obj("cube", (0.8, 1.73, 1.32), (0.012, 0.012, 0.3), toon("brass", PAL["gold"]), name="PENDULUM")
    pend.parent = piv; pend.location = (0, 0, -0.3)
    fc = piv.driver_add("rotation_euler", 1); fc.driver.expression = "0.25*sin(frame*3.14159/30)"  # 1 tick per second
    # candles
    for x, z in ((-0.7, 1.05), (-0.45, 1.0), (0.45, 1.05)):
        obj("cube", (x, 1.5, z - 0.35), (0.12, 0.12, 0.3), toon("table", PAL["wood"]))
        obj("cyl", (x, 1.5, z), (0.025, 0.025, 0.1), toon("wax", PAL["cream"]), vertices=10)
        obj("sphere", (x, 1.5, z + 0.13), (0.015, 0.015, 0.03), toon("flame", (1, 0.7, 0.3), emit=10))
        point((x, 1.45, z + 0.15), 15)
    camera_and_slot(); finish("parlor")


balcony(); bayou(); parlor()
print("SCENES DONE")
