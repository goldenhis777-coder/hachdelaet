"""MaksFX премиум-проба, вариант 4: настоящие 3D-монеты (Blender/Cycles через pip-пакет bpy) → спрайты PNG с прозрачностью.

    /opt/bpyenv/bin/python samples/obuch/premium/src/coins.py [samples] [maxN]

Что рендерится (одна камера, одна рамка — спрайты стыкуются без подгонки):
  coins/stack_NN.png   стопка из N монет (N = 0..maxN) с мягкой контактной тенью (shadow catcher)
  coins/flip_K.png     одна монета в полёте, поворот K·30° вокруг горизонтальной оси (для «слетающих» монет)
В HTML стопка «тает» переключением stack_N → stack_N−1, а верхняя монета улетает спрайтом flip_K.
"""
import math, os, sys, time
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "coins")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
SAMPLES = int(argv[0]) if len(argv) > 0 else 48
MAXN = int(argv[1]) if len(argv) > 1 else 20
os.makedirs(OUT, exist_ok=True)

R, TH = 0.5, 0.085                     # радиус и толщина монеты (ед. Blender)
W_U, H_U = 2.2, 2.6                    # рамка орто-камеры, ед.
RES = (660, 780)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception: pass
    sc.cycles.max_bounces = 6
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    return sc


def mat_gold():
    m = bpy.data.materials.new("gold"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.96, 0.56, 0.13, 1)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.2
    return m


def mat_emb():
    m = bpy.data.materials.new("emb"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.78, 0.38, 0.07, 1)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.5
    return m


def coin(gold, emb, z=0.0, rz=0.0, dx=0.0, dy=0.0, name="c"):
    """монета: цилиндр с фаской + выпуклый обод + «$» на аверсе; возвращает пустышку-родителя"""
    bpy.ops.object.empty_add(location=(dx, dy, z + TH / 2)); root = bpy.context.object; root.name = name
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=R, depth=TH, location=(0, 0, 0)); c = bpy.context.object
    bev = c.modifiers.new("b", "BEVEL"); bev.width = 0.012; bev.segments = 3; bev.limit_method = "ANGLE"
    c.data.materials.append(gold); bpy.ops.object.shade_smooth(); c.parent = root
    # гурт (рифление по ребру) — тонкие продольные бороздки нормалью: дешевле — массив тонких брусков не нужен, хватает обода
    for zz in (TH / 2, -TH / 2):
        bpy.ops.mesh.primitive_torus_add(major_radius=R - 0.035, minor_radius=0.011, major_segments=96, minor_segments=10, location=(0, 0, zz)); t = bpy.context.object
        t.data.materials.append(gold); bpy.ops.object.shade_smooth(); t.parent = root
    bpy.ops.object.text_add(location=(0, 0, TH / 2 - 0.002)); tx = bpy.context.object
    tx.data.body = "$"; tx.data.align_x = "CENTER"; tx.data.align_y = "CENTER"; tx.data.size = 0.62; tx.data.extrude = 0.008
    tx.data.bevel_depth = 0.004; tx.data.materials.append(emb); tx.parent = root
    root.rotation_euler = (0, 0, rz)
    return root


def studio(sc):
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.82, 0.86, 0.92, 1); bg.inputs["Strength"].default_value = 0.12
    def area(name, loc, rot, size, energy, col=(1, 1, 1)):
        bpy.ops.object.light_add(type="AREA", location=loc, rotation=rot); l = bpy.context.object
        l.data.size = size; l.data.energy = energy; l.data.color = col; l.name = name
    area("key", (-1.6, -2.2, 4.2), (math.radians(35), 0, math.radians(-36)), 4.5, 1000, (1, .97, .92))
    area("fill", (3.0, -1.6, 1.6), (math.radians(70), 0, math.radians(60)), 4.0, 140, (.85, .93, 1))
    area("rim", (0.6, 3.0, 2.4), (math.radians(-55), 0, math.radians(170)), 2.0, 700)
    area("top", (0, 0, 4.5), (0, 0, 0), 5.0, 120)
    # «софтбоксы» для отражений металла (вне кадра): светлые плоскости
    for i, (x, y, z, rx, rz) in enumerate([(-3.5, -1.0, 1.2, 80, -70), (3.5, -0.5, 1.0, 80, 70), (0, -4.0, 2.2, 65, 0), (0, 4.5, 4.0, -40, 0)]):
        bpy.ops.mesh.primitive_plane_add(size=(2.6 if i < 3 else 5.0), location=(x, y, z), rotation=(math.radians(rx), 0, math.radians(rz))); p = bpy.context.object
        m = bpy.data.materials.new(f"sb{i}"); m.use_nodes = True; nt = m.node_tree
        for n in list(nt.nodes): nt.nodes.remove(n)
        e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = [3.0, 3.0, 0.8, 0.45][i]
        o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0]); p.data.materials.append(m)
        p.visible_camera = False; p.visible_shadow = False


def camera(sc, elev=22):
    bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
    cam.data.type = "ORTHO"; cam.data.ortho_scale = H_U
    e = math.radians(elev); dist = 12
    cy = 0.85                                            # центр рамки по высоте (стопка растёт вверх от z=0)
    cam.location = (0, -dist * math.cos(e), cy + dist * math.sin(e))
    cam.rotation_euler = (math.pi / 2 - e, 0, 0)
    sc.render.pixel_aspect_x = 1


def catcher():
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0)); p = bpy.context.object; p.is_shadow_catcher = True
    return p


def jitter(i):
    return (math.sin(i * 12.9898) * 0.018, math.sin(i * 78.233) * 0.014, math.sin(i * 3.7) * 0.9)


def render_stacks():
    t = time.time()
    for n in range(int(os.environ.get("NMIN", 0)), MAXN + 1):
        sc = reset(); g, e = mat_gold(), mat_emb(); studio(sc); camera(sc); catcher()
        for i in range(n):
            dx, dy, rz = jitter(i)
            coin(g, e, z=i * TH, rz=rz, dx=dx, dy=dy, name=f"c{i}")
        sc.render.filepath = os.path.join(OUT, f"stack_{n:02d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"stack {n}: {time.time() - t:.0f} с", flush=True)


def render_flips():
    t = time.time()
    for k in range(12):
        sc = reset(); g, e = mat_gold(), mat_emb(); studio(sc); camera(sc)
        r = coin(g, e, z=0.9, name="f")
        r.rotation_euler = (math.radians(k * 30), math.radians(k * 11), 0.4)
        sc.render.filepath = os.path.join(OUT, f"flip_{k:02d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"flip {k}: {time.time() - t:.0f} с", flush=True)


if __name__ == "__main__":
    what = os.environ.get("WHAT", "stacks,flips")
    if "test" in what:
        sc = reset(); g, e = mat_gold(), mat_emb(); studio(sc); camera(sc); catcher()
        for i in range(6):
            dx, dy, rz = jitter(i); coin(g, e, z=i * TH, rz=rz, dx=dx, dy=dy)
        sc.render.filepath = os.path.join(OUT, "test.png"); bpy.ops.render.render(write_still=True)
    if "stacks" in what: render_stacks()
    if "flips" in what: render_flips()
