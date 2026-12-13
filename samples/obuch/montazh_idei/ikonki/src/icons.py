"""3D-иконки для идеи «иконки у плеча Макса»: 8 иконок × 3 материала (A глянец, B clay, C стекло) → PNG с альфой.

/opt/bpyenv/bin/python icons.py VAR ICONS FRAMES SAMPLES OUT
  VAR: A|B|C, ICONS: coin,down,shield,calc,lever,time,piggy,check (через запятую), FRAMES: 0-11 или 11, SAMPLES: число
Кадр k (0..11) — поворот при появлении: рысканье −70° → −18°, наклон 14° → 0 (ease-out); кадр 11 — итоговая поза.
"""
import math, os, sys
import bpy

argv = sys.argv[1:]
VAR, ICONS, FR, SAMPLES, OUT = argv[0], argv[1].split(","), argv[2], int(argv[3]), argv[4]
if "-" in FR: a, b = FR.split("-"); FRAMES = list(range(int(a), int(b) + 1))
else: FRAMES = [int(x) for x in FR.split(",")]
RES = int(os.environ.get("RES", 360))
os.makedirs(OUT, exist_ok=True)


def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)


def pastel(c, k=0.42):
    return tuple(x * (1 - k) + 0.82 * k for x in c)


COL = {"glass": (0.9, 0.92, 0.95), "teal": lin("00C2A8"), "red": lin("EF4444"), "green": lin("22C55E"), "gold": (0.96, 0.56, 0.13), "violet": lin("6D5EF6"),
       "ink": lin("1A1F27"), "white": (0.86, 0.87, 0.9), "sand": (0.9, 0.62, 0.22), "pink": lin("F6A6B8")}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception: pass
    sc.cycles.max_bounces = 8; sc.cycles.transmission_bounces = 8
    sc.render.film_transparent = True
    try: sc.cycles.film_transparent_glass = True
    except Exception: pass
    sc.render.resolution_x = sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = {"A": "AgX - Punchy", "B": "AgX - Base Contrast", "C": "AgX - Punchy"}[VAR]
    return sc


def setin(b, names, v):
    for n in names if isinstance(names, (list, tuple)) else [names]:
        if n in b.inputs: b.inputs[n].default_value = v; return


_M = {}


def mat(role):
    """role: имя цвета из COL; материал по варианту."""
    key = (VAR, role)
    if key in _M: return _M[key]
    m = bpy.data.materials.new(f"{VAR}_{role}"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    c = COL[role]
    metal = role in ("gold", "sand")
    if role == "glass":
        if VAR == "B": c = (0.9, 0.92, 0.95)
        else:
            setin(b, "Base Color", (0.95, 0.97, 1, 1)); setin(b, "Roughness", 0.02); setin(b, ["Transmission Weight", "Transmission"], 1.0); setin(b, "IOR", 1.45)
            if VAR == "C": setin(b, ["Emission Color", "Emission"], (*COL["teal"], 1)); setin(b, "Emission Strength", 0.25)
            _M[key] = m; return m
    if VAR == "A":
        setin(b, "Base Color", (*c, 1)); setin(b, "Metallic", 1.0 if metal else 0.0)
        setin(b, "Roughness", 0.22 if metal else 0.12); setin(b, ["Coat Weight", "Clearcoat"], 0.0 if metal else 1.0)
        setin(b, ["Coat Roughness", "Clearcoat Roughness"], 0.05)
    elif VAR == "B":
        pc = pastel(c, {"ink": 0.4, "gold": 0.12, "sand": 0.12, "white": 0.0}.get(role, 0.22))
        setin(b, "Base Color", (*pc, 1)); setin(b, "Metallic", 0.0); setin(b, "Roughness", 0.9)
        setin(b, ["Specular IOR Level", "Specular"], 0.25)
        setin(b, ["Subsurface Weight", "Subsurface"], 0.12); setin(b, "Subsurface Radius", (0.3, 0.2, 0.15))
    else:   # стекло с цветным свечением
        gc = tuple(min(1, x * 0.85 + 0.12) for x in c)
        setin(b, "Base Color", (*gc, 1)); setin(b, "Metallic", 0.0); setin(b, "Roughness", 0.04)
        setin(b, ["Transmission Weight", "Transmission"], 1.0); setin(b, "IOR", 1.45)
        setin(b, ["Emission Color", "Emission"], (*c, 1)); setin(b, "Emission Strength", 1.8 if role != "white" else 0.5)
    _M[key] = m
    return m


def smooth(o, bevel=None, seg=4):
    if bevel:
        bv = o.modifiers.new("b", "BEVEL"); bv.width = bevel; bv.segments = seg; bv.limit_method = "ANGLE"
    try: bpy.ops.object.shade_smooth()
    except Exception: pass
    try: bpy.ops.object.shade_auto_smooth()
    except Exception: pass


def put(o, role, parent):
    o.data.materials.append(mat(role)); o.parent = parent; return o


def cube(parent, role, loc, scale, bevel=0.05, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = scale
    bpy.ops.object.transform_apply(scale=True); smooth(o, bevel); return put(o, role, parent)


def cyl(parent, role, loc, r, d, rot=(0, 0, 0), bevel=0.02, verts=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d, location=loc, rotation=rot); o = bpy.context.object
    smooth(o, bevel, 3); return put(o, role, parent)


def curve_obj(parent, role, pts, depth, closed=False, fill2d=False, extrude=0.0, bevel=0.0):
    cu = bpy.data.curves.new("c", "CURVE"); cu.dimensions = "2D" if fill2d else "3D"
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, (x, y) in enumerate(pts): sp.points[i].co = (x, y, 0, 1)
    sp.use_cyclic_u = closed
    if fill2d:
        cu.fill_mode = "BOTH"; cu.extrude = extrude; cu.bevel_depth = bevel; cu.bevel_resolution = 4
    else:
        cu.bevel_depth = depth; cu.bevel_resolution = 6; cu.use_fill_caps = True
    o = bpy.data.objects.new("c", cu); bpy.context.collection.objects.link(o)
    o.rotation_euler = (math.pi / 2, 0, 0)          # плоскость XY кривой → вертикальная XZ (лицом к камере)
    o.data.materials.append(mat(role)); o.parent = parent
    return o


# ---------------- модели (в плоскости XZ, лицом к −Y, вписаны примерно в ±0,8) ----------------
def m_coin(p):
    for i in range(4):
        z = -0.55 + i * 0.17; dx = [0, .04, -.03, .02][i]
        cyl(p, "gold", (dx, 0, z), 0.62, 0.15, bevel=0.03, verts=96)
    bpy.ops.object.text_add(location=(0.02, 0, -0.55 + 3 * 0.17 + 0.075)); t = bpy.context.object
    t.data.body = "$"; t.data.align_x = "CENTER"; t.data.align_y = "CENTER"; t.data.size = 0.7; t.data.extrude = 0.03; t.data.bevel_depth = 0.01
    t.data.materials.append(mat("sand" if VAR != "C" else "gold")); t.parent = p
    p.rotation_euler = (math.radians(38), 0, 0)


def m_down(p):
    pts = [(-0.8, 0.62), (-0.35, 0.12), (-0.05, 0.36), (0.48, -0.32)]
    curve_obj(p, "red", pts, 0.085)
    dx, dy = 0.48 - (-0.05), -0.32 - 0.36; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    tip = (0.48 + ux * 0.32, -0.32 + uy * 0.32)
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.2, radius2=0, depth=0.36, location=(0.48 + ux * 0.14, 0, -0.32 + uy * 0.14)); c = bpy.context.object
    ang = math.atan2(uy, ux)
    c.rotation_euler = (0, math.pi / 2 - ang, 0); smooth(c); put(c, "red", p)
    # подложка: три столбика, падающие
    for i, h in enumerate((0.75, 0.5, 0.28)):
        cube(p, "white", (-0.55 + i * 0.5, 0.18, -0.8 + h / 2), (0.3, 0.12, h), bevel=0.04)


def shield_pts(s=1.0, n=48):
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((-0.62 + 1.24 * t, 0.72 + 0.06 * math.sin(math.pi * t)))
    right = [(0.62, 0.7 - 0.55 * t / 10) for t in range(1, 11)]
    pts = pts + right
    for i in range(1, n + 1):
        t = i / n; x = 0.62 * (1 - t ** 1.7); y = 0.15 - 0.97 * t
        pts.append((x, y))
    left = [(-x, y) for (x, y) in reversed(pts[n + 1:])]
    pts = pts + left[1:]
    return [(x * s, y * s) for x, y in pts]


def m_shield(p):
    curve_obj(p, "teal", shield_pts(), 0, closed=True, fill2d=True, extrude=0.1, bevel=0.05)
    o = curve_obj(p, "white", shield_pts(0.62), 0, closed=True, fill2d=True, extrude=0.04, bevel=0.03)
    o.location = (0, -0.13, 0.04)


def m_calc(p):
    cube(p, "ink" if VAR != "C" else "violet", (0, 0, 0), (1.05, 0.26, 1.45), bevel=0.1)
    cube(p, "teal", (0, -0.13, 0.46), (0.82, 0.05, 0.32), bevel=0.04)
    for r in range(3):
        for c in range(3):
            role = "white" if not (r == 2 and c == 2) else "red"
            cube(p, role, (-0.29 + c * 0.29, -0.15, 0.06 - r * 0.25), (0.21, 0.07, 0.17), bevel=0.035)


def m_lever(p):
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.36, radius2=0, depth=0.34, location=(0.05, 0, -0.5), rotation=(math.pi / 2, 0, 0))
    c = bpy.context.object; c.rotation_euler = (math.pi / 2, math.radians(30), 0); smooth(c, 0.03); put(c, "teal", p)
    cube(p, "gold" if VAR == "A" else "white", (0.0, 0, -0.18), (1.75, 0.2, 0.11), bevel=0.04, rot=(0, math.radians(14), 0))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(-0.72, 0, 0.12 + 0.02)); s = bpy.context.object; smooth(s); put(s, "teal", p)
    cube(p, "red", (0.7, 0, -0.27 + 0.03), (0.28, 0.26, 0.2), bevel=0.05, rot=(0, math.radians(14), 0))


def m_time(p):
    for z in (0.72, -0.72): cyl(p, "teal" if VAR != "A" else "gold", (0, 0, z), 0.5, 0.1, bevel=0.03)
    for a in (0, 120, 240):
        x, y = 0.42 * math.cos(math.radians(a + 90)), 0.42 * math.sin(math.radians(a + 90))
        cyl(p, "teal" if VAR != "A" else "gold", (x, y, 0), 0.035, 1.4, bevel=0.01, verts=16)
    for z in (0.33, -0.33):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.38, segments=64, ring_count=32, location=(0, 0, z)); o = bpy.context.object
        o.scale = (1, 1, 0.95); smooth(o); put(o, "glass", p)
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.33, radius2=0.02, depth=0.22, location=(0, 0, -0.56)); o = bpy.context.object; smooth(o); put(o, "sand", p)
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.02, radius2=0.18, depth=0.14, location=(0, 0, 0.12)); o = bpy.context.object; smooth(o); put(o, "sand", p)


def m_piggy(p):
    body = "green"
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.6, segments=64, ring_count=32, location=(0, 0, -0.08)); b = bpy.context.object
    b.scale = (1.05, 0.82, 0.82); smooth(b); put(b, body, p)
    cyl(p, body, (-0.66, 0, -0.04), 0.17, 0.16, rot=(0, math.pi / 2, 0), bevel=0.03)
    for y in (-0.2, 0.2):
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.12, radius2=0.0, depth=0.2, location=(-0.32, y, 0.42), rotation=(0, math.radians(-20), 0))
        o = bpy.context.object; smooth(o); put(o, body, p)
    for x in (-0.35, 0.35):
        for y in (-0.25, 0.25): cyl(p, body, (x, y, -0.52), 0.11, 0.14, bevel=0.03, verts=24)
    cyl(p, "gold", (0.08, 0, 0.62), 0.24, 0.07, rot=(math.pi / 2, 0, 0), bevel=0.015, verts=64)
    cube(p, "ink", (0.08, 0, 0.42), (0.3, 0.06, 0.04), bevel=0.015)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.04, location=(-0.42, -0.36, 0.12)); e = bpy.context.object; smooth(e); put(e, "ink", p)
    p.rotation_euler = (0, 0, math.radians(-15))


def m_check(p):
    curve_obj(p, "green", [(-0.6, 0.02), (-0.18, -0.42), (0.62, 0.55)], 0.15)


MODELS = {"coin": m_coin, "down": m_down, "shield": m_shield, "calc": m_calc, "lever": m_lever, "time": m_time, "piggy": m_piggy, "check": m_check}


def lights(sc):
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    def area(loc, rot, size, energy, col=(1, 1, 1)):
        bpy.ops.object.light_add(type="AREA", location=loc, rotation=rot); l = bpy.context.object
        l.data.size = size; l.data.energy = energy; l.data.color = col
    if VAR == "A":
        bg.inputs["Color"].default_value = (0.82, 0.86, 0.92, 1); bg.inputs["Strength"].default_value = 0.15
        area((-1.6, -2.2, 3.2), (math.radians(45), 0, math.radians(-36)), 3.5, 900, (1, .96, .9))
        area((3.0, -1.6, 1.2), (math.radians(75), 0, math.radians(60)), 3.0, 200, (.85, .95, 1))
        area((0.6, 3.0, 2.4), (math.radians(-55), 0, math.radians(170)), 2.0, 700)
        for i, (x, y, z, rx, rz, s, e) in enumerate([(-3.2, -1.0, 1.0, 80, -70, 2.4, 3.0), (3.2, -0.5, 0.8, 80, 70, 2.4, 2.5), (0, -4.0, 2.4, 65, 0, 3.0, 0.9)]):
            bpy.ops.mesh.primitive_plane_add(size=s, location=(x, y, z), rotation=(math.radians(rx), 0, math.radians(rz))); pl = bpy.context.object
            m = bpy.data.materials.new(f"sb{i}"); m.use_nodes = True; nt = m.node_tree
            for n in list(nt.nodes): nt.nodes.remove(n)
            em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = e
            o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], o.inputs[0]); pl.data.materials.append(m)
            pl.visible_camera = False; pl.visible_shadow = False
    elif VAR == "B":
        bg.inputs["Color"].default_value = (0.95, 0.93, 0.9, 1); bg.inputs["Strength"].default_value = 0.55
        area((-1.8, -2.6, 3.0), (math.radians(45), 0, math.radians(-34)), 6.0, 650, (1, .97, .93))
        area((2.6, -2.0, 1.0), (math.radians(75), 0, math.radians(55)), 5.0, 160, (.93, .96, 1))
    else:
        bg.inputs["Color"].default_value = (0.75, 0.82, 0.9, 1); bg.inputs["Strength"].default_value = 0.35
        area((-1.6, -2.2, 3.0), (math.radians(45), 0, math.radians(-36)), 3.0, 700)
        area((0.0, 3.0, 2.0), (math.radians(-60), 0, math.radians(180)), 3.0, 1300, (.8, .95, 1))
        area((2.8, -1.2, 0.4), (math.radians(80), 0, math.radians(65)), 2.5, 400)


def camera(sc):
    bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
    cam.data.type = "ORTHO"; cam.data.ortho_scale = 2.35
    e = math.radians(12); dist = 12
    cam.location = (0, -dist * math.cos(e), dist * math.sin(e)); cam.rotation_euler = (math.pi / 2 - e, 0, 0)


def eo(t): return 1 - (1 - t) ** 3


for icon in ICONS:
    sc = reset(); _M.clear(); lights(sc); camera(sc)
    bpy.ops.object.empty_add(location=(0, 0, 0)); root = bpy.context.object
    bpy.ops.object.empty_add(location=(0, 0, 0)); inner = bpy.context.object; inner.parent = root
    MODELS[icon](inner)
    for k in FRAMES:
        u = eo(k / 11)
        root.rotation_euler = (math.radians(14 * (1 - u)), 0, math.radians(-70 + 52 * u))
        sc.render.filepath = os.path.join(OUT, f"{icon}_{k:02d}.png")
        bpy.ops.render.render(write_still=True)
        print("done", VAR, icon, k, flush=True)
