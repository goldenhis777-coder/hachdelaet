"""Красная 3D-линия графика «рисуется» зигзагом вниз, на конце — стрелка-наконечник.
    blender -b --factory-startup -P pipeline/fx/bl_crash.py -- <out_dir> [кадров=40] [ширина=1000] [высота=800]"""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import bl_common as B

a = B.args(); out = a[0]; frames = int(a[1]) if len(a) > 1 else 40
rx = int(a[2]) if len(a) > 2 else 1000; ry = int(a[3]) if len(a) > 3 else 800
B.scene(rx, ry, frames)
red = B.mat("red", (0.85, 0.03, 0.06), rough=0.25, coat=0.8)

pts = [(-1.7, 0, 1.05), (-1.05, 0, 0.35), (-0.55, 0, 0.78), (0.15, 0, -0.25), (0.6, 0, 0.08), (1.45, 0, -1.0)]
cu = bpy.data.curves.new("line", "CURVE"); cu.dimensions = "3D"; cu.use_path = True
sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
for p, (x, y, z) in zip(sp.points, pts): p.co = (x, y, z, 1)
cu.bevel_depth = 0.085; cu.bevel_resolution = 8; cu.use_fill_caps = True
cu.bevel_factor_mapping_end = "SPLINE"   # по длине сплайна — как offset у Follow Path
line = bpy.data.objects.new("line", cu); bpy.context.collection.objects.link(line); line.data.materials.append(red)

bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.24, radius2=0.0, depth=0.42)
head = bpy.context.object; head.data.materials.append(red); B.smooth(head, 40)
fp = head.constraints.new("FOLLOW_PATH"); fp.target = line; fp.use_fixed_location = True; fp.use_curve_follow = True
fp.forward_axis = "FORWARD_Z"; fp.up_axis = "UP_Y"

draw = int(frames * 0.75)
for f in range(1, frames + 1):
    u = min(1.0, (f - 1) / max(1, draw - 1)); e = 1 - (1 - u) ** 3                    # ease-out
    e = max(0.002, e)
    cu.bevel_factor_end = e; cu.keyframe_insert("bevel_factor_end", frame=f)
    fp.offset_factor = e; fp.keyframe_insert("offset_factor", frame=f)
    head.scale = (1, 1, 1) if f > 1 else (0.01, 0.01, 0.01); head.keyframe_insert("scale", frame=f)

B.camera((-1.6, -7.2, 1.2), lens=46, target=(0, 0, 0))
B.light("key", (-3.5, -4.0, 4.0), 900, 4.0); B.light("rim", (3.5, 3.0, 2.5), 600, 3.0); B.light("fill", (3.0, -4.0, 0.0), 250, 4.0)
B.render(out)
