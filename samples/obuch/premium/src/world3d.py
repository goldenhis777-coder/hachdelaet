"""MaksFX премиум-проба, вариант 9 «Полный 3D-мир»: сцены блоков в Blender/Cycles (pip-пакет bpy) → кадры + якоря для надписей.

    /opt/bpyenv/bin/python samples/obuch/premium/src/world3d.py <блок> [samples] [fps] [кадры: all | 0,20,40]
    блоки: compare bignum chart growth bg   (bg — общий 3D-фон для formula и list: плашки поверх — в HTML)

Выход: src/w3d/<блок>/f_NNN.jpg (1280×720, растягиваются до 1080p в HTML) и src/w3d/<блок>/anchors.json —
экранные точки (1920×1080) именованных мест сцены на каждом кадре: по ним HTML ставит цифры и подписи, и они «едут» с камерой.
Время и анимация — та же, что в DEMO (premium.html): beats продублированы здесь (держать одинаковыми).
"""
import json, math, os, sys, time
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
BLOCK = argv[0]
SAMPLES = int(argv[1]) if len(argv) > 1 else 10
FPS = int(argv[2]) if len(argv) > 2 else 15
ONLY = None if len(argv) < 4 or argv[3] == "all" else [int(x) for x in argv[3].split(",")]
OUT = os.path.join(HERE, "w3d", BLOCK); os.makedirs(OUT, exist_ok=True)
RES = (1280, 720)

DEMO = {
    "compare": dict(dur=3.9, beats=dict(a=.3, b=.5, m=.85, mstep=.14, cnt=1.55, cntd=.6, res=2.2, stamp=2.75)),
    "bignum": dict(dur=2.8, value=97.6, beats=dict(cnt=.3, cntd=1.3, cap=1.15)),
    "chart": dict(dur=3.5, entry=64000, stop=62400, target=68000, lo=61500, hi=68900, grid=[62000, 64000, 66000, 68000], n=46, entryI=27, noise=380,
                  path=[[0, 63300], [.12, 64400], [.25, 63000], [.38, 63900], [.5, 62900], [.59, 64000], [.68, 64800], [.76, 64300], [.86, 66300], [.93, 66900], [1, 68150]],
                  beats=dict(draw=.1, drawd=.9, entry=.95, stop=1.2, target=1.45, zone=1.65, run=2.0, rund=.85)),
    "growth": dict(dur=3.3, start=100, r=.05, add=50, months=12, max=1050, beats=dict(cols=.25, step=.08, curve=.35, lab=1.75, leg=2.0)),
    "bg": dict(dur=3.7, beats={}),
}
D = DEMO[BLOCK]; B = D["beats"]

cl = lambda x, a=0.0, b=1.0: min(b, max(a, x))
E = {"lin": lambda u: u, "oc": lambda u: 1 - (1 - u) ** 3, "oq": lambda u: 1 - (1 - u) ** 4, "iq": lambda u: u ** 3,
     "ioc": lambda u: 4 * u ** 3 if u < .5 else 1 - (-2 * u + 2) ** 3 / 2, "ios": lambda u: -(math.cos(math.pi * u) - 1) / 2,
     "ob": lambda u: 1 + 2.6 * (u - 1) ** 3 + 1.6 * (u - 1) ** 2,
     "sp": lambda u: 1.0 if u >= 1 else 1 - math.exp(-6.2 * u) * math.cos(12.5 * u)}
R = lambda t, a, d, e="oc": E[e](cl((t - a) / max(d, 1e-6)))
hsh = lambda n: (lambda x: x - math.floor(x))(math.sin(n * 127.1 + 311.7) * 43758.5453)


# ---------------- сцена ----------------
def glow(name, col, fac=.12, strength=1.0):
    """светящийся полупрозрачный объём: прозрачность + немного свечения (зоны стопа и цели)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = strength
    mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = fac; out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0]); return m


def mat(name, col, rough=.2, metal=0.0, trans=0.0, emit=0.0, ecol=None, alpha=1.0, ior=1.45, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    b.inputs["Transmission Weight"].default_value = trans; b.inputs["IOR"].default_value = ior; b.inputs["Alpha"].default_value = alpha
    b.inputs["Coat Weight"].default_value = coat
    if emit: b.inputs["Emission Color"].default_value = (*(ecol or col), 1); b.inputs["Emission Strength"].default_value = emit
    return m


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception: pass
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 3; sc.cycles.transmission_bounces = 6; sc.cycles.transparent_max_bounces = 6
    sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 93
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.006, 0.007, 0.010, 1); w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1
    # тёмная студия: глянцевый пол + задник с мягким бирюзовым свечением
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0)); fl = bpy.context.object
    fl.data.materials.append(mat("floor", (0.010, 0.011, 0.014), rough=.22, coat=.0))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 9, 4), rotation=(math.radians(90), 0, 0)); bk = bpy.context.object; bk.scale = (40, 12, 1)
    m = bpy.data.materials.new("back"); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    tc = nt.nodes.new("ShaderNodeTexCoord"); gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.2, 5.5, 1); mp.inputs["Location"].default_value = (0, -0.25, 0)
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color = (0, 0, 0, 1); ramp.color_ramp.elements[1].color = (0.0, 0.11, 0.10, 1)
    em = nt.nodes.new("ShaderNodeEmission"); out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tc.outputs["UV"], mp.inputs[0]); nt.links.new(mp.outputs[0], gr.inputs[0]); nt.links.new(gr.outputs[1], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0]); bk.data.materials.append(m)

    def area(loc, energy, size, col=(1, 1, 1), look=(0, 0, 0.8)):
        bpy.ops.object.light_add(type="AREA", location=loc); l = bpy.context.object; l.data.energy = energy; l.data.size = size; l.data.color = col
        d = Vector(look) - Vector(loc); l.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); return l
    area((-4, -4, 6), 1400, 5, (1, .96, .92))
    area((5, 3.5, 3), 900, 3, (.25, 1, .9))          # бирюзовый контровой
    area((-5, 4, 2.5), 700, 3, (.55, .45, 1))        # фиолетовый контровой
    area((0, -2, 7), 300, 8)
    return sc


def camera(sc):
    bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
    cam.data.lens = 50; cam.data.sensor_width = 36
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8
    return cam


def look(cam, pos, tgt, focus=None):
    cam.location = Vector(pos); d = Vector(tgt) - Vector(pos)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = (Vector(focus or tgt) - Vector(pos)).length


def lerp(a, b, u): return [a[i] + (b[i] - a[i]) * u for i in range(len(a))]


GOLD = None


def coin(z, x=0.0, y=0.0, rz=0.0, name="c"):
    global GOLD
    if GOLD is None: GOLD = (mat("gold", (0.96, 0.56, 0.13), rough=.2, metal=1), mat("emb", (0.78, 0.38, 0.07), rough=.5, metal=1))
    g, e = GOLD
    R0, TH = 0.5, 0.085
    bpy.ops.object.empty_add(location=(x, y, z + TH / 2)); root = bpy.context.object; root.name = name
    bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=R0, depth=TH); c = bpy.context.object
    bev = c.modifiers.new("b", "BEVEL"); bev.width = 0.012; bev.segments = 3; bev.limit_method = "ANGLE"
    c.data.materials.append(g); bpy.ops.object.shade_smooth(); c.parent = root
    for zz in (TH / 2, -TH / 2):
        bpy.ops.mesh.primitive_torus_add(major_radius=R0 - 0.035, minor_radius=0.011, major_segments=72, minor_segments=8, location=(0, 0, zz)); t = bpy.context.object
        t.data.materials.append(g); bpy.ops.object.shade_smooth(); t.parent = root
    bpy.ops.object.text_add(location=(0, 0, TH / 2 - 0.002)); tx = bpy.context.object
    tx.data.body = "$"; tx.data.align_x = "CENTER"; tx.data.align_y = "CENTER"; tx.data.size = 0.62; tx.data.extrude = 0.008; tx.data.bevel_depth = 0.004
    tx.data.materials.append(e); tx.parent = root
    root.rotation_euler = (0, 0, rz)
    return root


def hide(o, h):
    o.hide_render = h
    for ch in o.children_recursive: ch.hide_render = h


def box(name, x0, x1, y0, y1, z0, z1, m, origin=None):
    """прямоугольный брусок; origin — точка опоры для масштаба (по умолчанию низ-центр)"""
    ox, oy, oz = origin or ((x0 + x1) / 2, (y0 + y1) / 2, z0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(ox, oy, oz)); o = bpy.context.object; o.name = name
    me = o.data
    for v in me.vertices:
        v.co.x = (x1 if v.co.x > 0 else x0) - ox; v.co.y = (y1 if v.co.y > 0 else y0) - oy; v.co.z = (z1 if v.co.z > 0 else z0) - oz
    bev = o.modifiers.new("b", "BEVEL"); bev.width = min(0.02, (x1 - x0) / 4, (z1 - z0) / 4 + 1e-4); bev.segments = 2
    o.data.materials.append(m); return o


# ---------------- блоки ----------------
def build_compare(sc, cam):
    sts = {}
    for side, x in (("A", -1.35), ("B", 1.35)):
        cs = []
        for i in range(10):
            cs.append(coin(i * 0.085, x + math.sin(i * 12.98) * .018, math.sin(i * 78.2) * .014, math.sin(i * 3.7) * .9, f"{side}{i}"))
        sts[side] = (x, cs)
    anchors = {"A_lab": (-1.35, 0, 1.0), "B_lab": (1.35, 0, 1.0), "A_base": (-1.35, -0.55, 0), "B_base": (1.35, -0.55, 0), "mid": (0, 0, 0.9)}
    base = {o.name: (o.location.copy(), o.rotation_euler.copy()) for _, cs in sts.values() for o in cs}

    def flights(side):
        x, cs = sts[side]; fl = []
        for j in range(5):
            t = B["m"] + j * B["mstep"] + .06
            if side == "B": fl += [(cs[9 - 2 * j - q], t + q * .05, 1, q) for q in range(2)]
            elif j == 4: fl.append((cs[9], t, -1, 0))
        return fl
    FL = flights("A") + flights("B")

    def frame(t):
        u = E["ios"](cl(t / D["dur"]))
        look(cam, lerp((-1.2, -8.2, 2.3), (0.6, -7.6, 2.7), u), lerp((-0.1, 0, 1.05), (0.1, 0, 1.0), u), focus=(0, 0, .5))
        for o, t0, dirx, q in FL:
            l0, r0 = base[o.name]; uu = (t - t0) / .8
            if uu < 0: o.location = l0; o.rotation_euler = r0; hide(o, False); continue
            if uu > 1: hide(o, True); continue
            hide(o, False)
            o.location = (l0.x + dirx * (1.6 + q * .5) * E["oc"](uu), l0.y - 1.2 * uu, l0.z + 1.3 * math.sin(math.pi * min(1, uu * 1.05)) - 1.6 * uu * uu)
            o.rotation_euler = (r0.x + uu * 7 * dirx, r0.y + uu * 4, r0.z + uu * 3)
    return frame, anchors


def build_bignum(sc, cam):
    C = (0, 0, 1.55); RR = 1.25
    def ring(name, m, bevel):
        cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("NURBS")
        n = 96; sp.points.add(n - 1)
        for i in range(n):           # окружность от верхней точки по часовой стрелке (как видно из камеры с −Y)
            a = math.pi / 2 - 2 * math.pi * i / (n - 1)
            sp.points[i].co = (RR * math.cos(a), 0, RR * math.sin(a), 1)
        sp.use_endpoint_u = True; sp.order_u = 4; cu.bevel_depth = bevel; cu.bevel_resolution = 8; cu.use_fill_caps = True
        o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); o.location = C; o.data.materials.append(m); return o
    trk = ring("trk", mat("trk", (0.03, 0.035, 0.045), rough=.25, coat=.5), 0.13)
    arc = ring("arc", mat("arc", (0.75, 0.02, 0.02), rough=.12, coat=1, emit=.5, ecol=(1, .08, .06)), 0.17)
    trk.data.bevel_factor_end = 1.0
    # стеклянный диск-подложка внутри кольца — числу есть на чём «стоять»
    anchors = {"c": C, "cap": (0, -0.4, 0.05)}

    def frame(t):
        u = E["ios"](cl(t / D["dur"]))
        look(cam, lerp((-1.9, -12.6, 1.2), (1.0, -11.2, 1.75), u), lerp((0, 0, 1.45), (0, 0, 1.5), u), focus=C)
        v = E["ioc"](cl((t - B["cnt"]) / B["cntd"])) * D["value"] / 100
        arc.data.bevel_factor_end = max(0.001, v); hide(arc, v < .004)
    return frame, anchors


def candles(d):
    K, N, out, prev = d["path"], d["n"], [], d["path"][0][1]
    for i in range(N):
        x = i / (N - 1); j = 0
        while j < len(K) - 2 and K[j + 1][0] < x: j += 1
        (x0, y0), (x1, y1) = K[j], K[j + 1]; u = (x - x0) / (x1 - x0); uu = u * u * (3 - 2 * u)
        c = y0 + (y1 - y0) * uu + (hsh(i * 3.3) - .5) * d["noise"]
        o = prev; hi = max(o, c) + hsh(i * 7.1) * d["noise"] * .6; lo = min(o, c) - hsh(i * 5.7) * d["noise"] * .6
        out.append(dict(o=o, c=c, hi=hi, lo=lo)); prev = c
    return out


def build_chart(sc, cam):
    cs = candles(D); N = len(cs); ie = D["entryI"]
    X = lambda i: -3.3 + 6.0 * (i + .5) / N
    Z = lambda p: 0.35 + 2.6 * (p - D["lo"]) / (D["hi"] - D["lo"])
    mg, mr = mat("up", (0.02, 0.6, 0.22), rough=.15, coat=1, emit=.25, ecol=(0, .9, .3)), mat("dn", (0.75, 0.04, 0.04), rough=.15, coat=1, emit=.25, ecol=(1, .05, .05))
    bodies = []
    for i, c in enumerate(cs):
        m = mg if c["c"] >= c["o"] else mr
        z0, z1 = Z(min(c["o"], c["c"])), Z(max(c["o"], c["c"])); z1 = max(z1, z0 + .02)
        b = box(f"b{i}", X(i) - .045, X(i) + .045, -.045, .045, z0, z1, m, origin=(X(i), 0, (z0 + z1) / 2))
        w = box(f"w{i}", X(i) - .007, X(i) + .007, -.007, .007, Z(c["lo"]), Z(c["hi"]), m, origin=(X(i), 0, (Z(c["lo"]) + Z(c["hi"])) / 2))
        bodies.append((b, w))
    xE, xR = X(ie), 3.0
    lines = {}
    for nm, p, col, em in (("E", D["entry"], (1, 1, 1), 4), ("S", D["stop"], (1, .12, .1), 5), ("T", D["target"], (.1, 1, .45), 5)):
        lines[nm] = box("l" + nm, xE, xR, -.012, .012, Z(p) - .012, Z(p) + .012, mat("m" + nm, col, emit=em, ecol=col), origin=(xE, 0, Z(p)))
    zr = box("zr", xE, xR, .06, .1, Z(D["stop"]), Z(D["entry"]), glow("zr", (1, .08, .06), .16, 1.2), origin=(xE, .08, Z(D["entry"])))
    zg = box("zg", xE, xR, .06, .1, Z(D["entry"]), Z(D["target"]), glow("zg", (.1, 1, .4), .12, 1.0), origin=(xE, .08, Z(D["entry"])))
    gm = mat("grid", (.2, .25, .3), emit=.08, ecol=(.45, .55, .65))
    for p in D["grid"]: box(f"g{p}", -3.4, 3.1, .3, .305, Z(p) - .003, Z(p) + .003, gm)
    anchors = {f"g{p}": (-3.45, .3, Z(p)) for p in D["grid"]}
    anchors.update({"E": (xR, 0, Z(D["entry"])), "S": (xR, 0, Z(D["stop"])), "T": (xR, 0, Z(D["target"])), "hit": (X(N - 1), 0, Z(cs[-1]["hi"])), "eP": (xE, 0, Z(D["entry"]))})

    def frame(t):
        u = E["ios"](cl(t / D["dur"]))
        look(cam, lerp((-2.9, -6.9, 2.1), (0.9, -8.4, 2.4), u), lerp((-1.2, 0, 1.4), (0.5, 0, 1.75), u), focus=lerp((-1.2, 0, 1.4), (1.2, 0, 1.7), u))
        n = (ie + 1) * R(t, B["draw"], B["drawd"], "ioc") + (N - ie - 1) * R(t, B["run"], B["rund"], "ioc")
        for i, (b, w) in enumerate(bodies):
            k = cl(n - i); s = E["ob"](k) if k > 0 else 0
            for o in (b, w): o.scale = (1, 1, max(.001, s)); o.hide_render = k <= 0
        for nm, bt in (("E", "entry"), ("S", "stop"), ("T", "target")):
            e = R(t, B[bt], .5, "ioc"); lines[nm].scale = (max(.001, e), 1, 1); lines[nm].hide_render = e <= 0
        z = R(t, B["zone"], .5, "ioc")
        for o in (zr, zg): o.scale = (1, 1, max(.001, z)); o.hide_render = z <= 0
    return frame, anchors


def build_growth(sc, cam):
    M = D["months"]; tot, base = [], []; c = D["start"]
    for m in range(M + 1): tot.append(c); base.append(c - D["add"] * m); c = c * (1 + D["r"]) + D["add"]
    X = lambda m: -3.0 + 6.0 * m / M; H = lambda v: 2.7 * v / D["max"]
    mt = mat("gt", (0.0, 0.76, 0.66), rough=.06, trans=1, emit=.25, ecol=(0, .8, .7), ior=1.4)
    mv = mat("gv", (0.43, 0.37, 0.96), rough=.06, trans=1, emit=.25, ecol=(.45, .38, 1), ior=1.4)
    cols = []
    for m in range(M + 1):
        a = box(f"a{m}", X(m) - .16, X(m) + .16, -.16, .16, 0, H(base[m]), mt, origin=(X(m), 0, 0))
        b = box(f"v{m}", X(m) - .16, X(m) + .16, -.16, .16, H(base[m]), H(tot[m]), mv, origin=(X(m), 0, 0))
        cols.append((a, b))
    solo = D["start"] * (1 + D["r"]) ** M
    sl = box("solo", -3.3, 3.3, .25, .26, H(solo) - .006, H(solo) + .006, mat("sl", (.8, .85, .9), emit=1.2, ecol=(.8, .85, .9)), origin=(-3.3, .25, H(solo)))
    anchors = {"top": (X(M), 0, H(tot[M]) + .05), "solo": (-3.3, .25, H(solo)), **{f"m{m}": (X(m), -.4, 0) for m in (0, 3, 6, 9, 12)}}

    def frame(t):
        u = E["ios"](cl(t / D["dur"]))
        look(cam, lerp((-3.4, -8.4, 1.0), (1.5, -11.2, 2.5), u), lerp((-0.9, 0, 1.0), (0.3, 0, 1.4), u), focus=lerp((-1, 0, .8), (1.0, 0, 1.2), u))
        for m, (a, b) in enumerate(cols):
            k = R(t, B["cols"] + m * B["step"], .5, "oc")
            for o in (a, b): o.scale = (1, 1, max(.001, k)); o.hide_render = k <= 0.002
        e = R(t, B["lab"] + .2, .5, "ioc"); sl.scale = (max(.001, e), 1, 1); sl.hide_render = e <= 0
    return frame, anchors


def build_bg(sc, cam):
    objs = []
    for i, (x, y, z, s) in enumerate([(-3.4, 1.5, 2.6, 1), (3.6, 2.5, 1.0, 1), (2.6, -0.5, 3.0, .8), (-2.4, 3.5, 0.7, 1.2), (4.4, 4.5, 3.4, 1)]):
        o = coin(0, x, y, 0, f"bc{i}"); o.location.z = z; o.scale = (s, s, s); objs.append((o, i))
    mt = mat("cube", (0.0, 0.76, 0.66), rough=.05, trans=1, emit=.2, ecol=(0, .8, .7))
    mv = mat("cubev", (0.43, 0.37, 0.96), rough=.05, trans=1, emit=.2, ecol=(.45, .38, 1))
    for i, (x, y, z, s, m) in enumerate([(-4.4, 3, 1.5, .7, mt), (1.0, 5, 3.6, .9, mv), (5.0, 1, 2.1, .6, mt), (-1.2, 6, 1.0, .8, mv)]):
        bpy.ops.mesh.primitive_cube_add(size=s, location=(x, y, z)); o = bpy.context.object; o.data.materials.append(m)
        bv = o.modifiers.new("b", "BEVEL"); bv.width = .06; bv.segments = 4; objs.append((o, 10 + i))
    cam.data.dof.aperture_fstop = 1.6

    def frame(t):
        u = cl(t / D["dur"])
        look(cam, lerp((-0.6, -8.0, 2.2), (0.6, -7.4, 2.4), u), (0, 2, 2.0), focus=(0, -1.5, 2.0))
        for o, i in objs:
            o.rotation_euler = (0.6 + t * .35 * (1 + i % 3 * .3), 0.3 + t * .25, t * .4 + i)
    return frame, {}


def main():
    sc = setup(); cam = camera(sc)
    frame, anchors = {"compare": build_compare, "bignum": build_bignum, "chart": build_chart, "growth": build_growth, "bg": build_bg}[BLOCK](sc, cam)
    n = int(round(D["dur"] * FPS)) + 1
    res = {"fps": FPS, "n": n, "frames": []}
    t0 = time.time()
    for f in range(n):
        t = f / FPS
        frame(t); bpy.context.view_layer.update()
        an = {}
        for k, p in anchors.items():
            v = world_to_camera_view(sc, cam, Vector(p)); an[k] = [round(v.x * 1920, 1), round((1 - v.y) * 1080, 1)]
        res["frames"].append(an)
        if ONLY is None or f in ONLY:
            sc.render.filepath = os.path.join(OUT, f"f_{f:03d}.jpg"); bpy.ops.render.render(write_still=True)
            print(f"{BLOCK} {f + 1}/{n}: {time.time() - t0:.0f} с", flush=True)
    json.dump(res, open(os.path.join(OUT, "anchors.json"), "w"))


main()
