"""Золотая монета ₿, крутится вокруг вертикальной оси (бесшовный цикл).
    blender -b --factory-startup -P pipeline/fx/bl_coin.py -- <out_dir> [кадров=48] [размер=640] [символ=₿]"""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import bl_common as B

a = B.args(); out = a[0]; frames = int(a[1]) if len(a) > 1 else 48; res = int(a[2]) if len(a) > 2 else 640
sym = a[3] if len(a) > 3 else "₿"
FONT = os.path.abspath("assets/fonts/Montserrat-Black.ttf")
B.scene(res, res, frames)

gold = B.mat("gold", (1.0, 0.62, 0.12), metallic=1.0, rough=0.33)
gold_hi = B.mat("gold_hi", (1.0, 0.70, 0.20), metallic=1.0, rough=0.14)
root = bpy.data.objects.new("coin", None); bpy.context.collection.objects.link(root)

bpy.ops.mesh.primitive_cylinder_add(vertices=160, radius=1.0, depth=0.17, rotation=(math.pi / 2, 0, 0))
body = bpy.context.object; body.data.materials.append(gold)
bv = body.modifiers.new("bevel", "BEVEL"); bv.width = 0.035; bv.segments = 5; bv.limit_method = "ANGLE"
B.smooth(body); body.parent = root

for s in (-1, 1):                     # выпуклый бортик с обеих сторон
    bpy.ops.mesh.primitive_torus_add(major_radius=0.87, minor_radius=0.05, major_segments=160, minor_segments=24,
                                     location=(0, s * 0.085, 0), rotation=(math.pi / 2, 0, 0))
    t = bpy.context.object; t.data.materials.append(gold_hi); B.smooth(t, 80); t.parent = root

font = bpy.data.fonts.load(FONT)
for s, flip in ((-1, False), (1, True)):   # символ на обеих сторонах, читается с каждой
    bpy.ops.object.text_add(location=(0, s * 0.088, 0.03), rotation=(math.pi / 2, 0, math.pi if flip else 0))
    tx = bpy.context.object; tx.data.body = sym; tx.data.font = font
    tx.data.align_x = "CENTER"; tx.data.align_y = "CENTER"; tx.data.size = 1.65
    tx.data.extrude = 0.035; tx.data.bevel_depth = 0.01; tx.data.bevel_resolution = 3
    tx.data.materials.append(gold_hi); tx.parent = root

root.rotation_euler = (0, 0, 0)
for f in range(1, frames + 2):            # ровная скорость, кадр frames+1 = кадр 1 → цикл без шва
    root.rotation_euler[2] = 2 * math.pi * (f - 1) / frames; root.keyframe_insert("rotation_euler", index=2, frame=f)
for fc in root.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation = "LINEAR"

B.camera((0, -6.6, 1.1), lens=72)
B.light("key", (-3.5, -4.0, 4.0), 900, 4.0); B.light("rim", (3.5, 3.0, 2.5), 700, 3.0, (1, 0.9, 0.75)); B.light("fill", (3.0, -4.0, 0.0), 250, 4.0)
B.light("front", (0, -10.0, 2.0), 1800, 9.0)          # большой софтбокс за камерой: плоские грани монеты светлые
B.render(out)
