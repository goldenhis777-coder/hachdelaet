"""Общее для 3D-сцен Blender (запуск: blender -b --factory-startup -P pipeline/fx/<сцена>.py -- <out_dir> [args]).
Студийный свет, прозрачный фон (PNG RGBA), Cycles на CPU — работает в GitHub Actions без видеокарты."""
import bpy, math, os, sys


def args():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def scene(res_x, res_y, frames, samples=40, fps=24):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
    try: sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception: sc.cycles.use_denoising = False
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = res_x, res_y, 100
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    try: sc.view_settings.view_transform = "Standard"
    except Exception: pass
    sc.frame_start, sc.frame_end, sc.render.fps = 1, frames, fps
    world()
    return sc


def world():
    """Мир-«софтбокс»: светлый верх, тёмный низ — красивые отражения на металле; сам фон в кадре прозрачный."""
    w = bpy.data.worlds.new("studio"); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; n = nt.nodes; n.clear()
    tc = n.new("ShaderNodeTexCoord"); sep = n.new("ShaderNodeSeparateXYZ"); ramp = n.new("ShaderNodeValToRGB")
    bg = n.new("ShaderNodeBackground"); out = n.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[0].color = (0.03, 0.03, 0.035, 1)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.9
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def light(name, loc, power, size=3.0, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, "AREA"); d.energy = power; d.size = size; d.color = color
    o = bpy.data.objects.new(name, d); bpy.context.collection.objects.link(o); o.location = loc
    look_at(o, (0, 0, 0)); return o


def look_at(obj, target):
    from mathutils import Vector
    d = Vector(target) - obj.location; obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def camera(loc, lens=70, target=(0, 0, 0)):
    c = bpy.data.cameras.new("cam"); c.lens = lens
    o = bpy.data.objects.new("cam", c); bpy.context.collection.objects.link(o); o.location = loc
    look_at(o, target); bpy.context.scene.camera = o; return o


def mat(name, color, metallic=0.0, rough=0.3, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if coat:
        for k in ("Coat Weight", "Clearcoat"):
            if k in b.inputs: b.inputs[k].default_value = coat; break
    return m


def smooth(obj, angle=35):
    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))       # Blender 4.1+
    except Exception:
        bpy.ops.object.shade_smooth()
        try: obj.data.use_auto_smooth = True; obj.data.auto_smooth_angle = math.radians(angle)   # Blender ≤ 4.0
        except Exception: pass
    obj.select_set(False)


def render(out_dir):
    """BL_FRAMES="a-b" — отрендерить только часть кадров (кусок для параллельной машины)."""
    os.makedirs(out_dir, exist_ok=True)
    fr = os.environ.get("BL_FRAMES")
    if fr: a, b = map(int, fr.split("-")); bpy.context.scene.frame_start, bpy.context.scene.frame_end = a, b
    bpy.context.scene.render.filepath = os.path.join(os.path.abspath(out_dir), "f_")
    bpy.ops.render.render(animation=True)
