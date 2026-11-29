# render_roblox.py
# Render verifikasi karakter Roblox/kotak (EEVEE, headless).
# Dijalankan: blender -b roblox-character.blend --python render_roblox.py
# Hasil:
#   roblox-hero.png      (tampak depan, pose istirahat, 720x1280)
#   roblox-pose.png      (pose tes: lengan kanan terangkat setinggi bahu,
#                          kaki kiri maju dengan lutut tertekuk, 720x1280)
#   turntable_frames/frame_XXXX.png (24 frame, 360x640, putaran 360 derajat)
# File .blend TIDAK disimpan ulang (aset tetap bersih).

import bpy
import math
import os
from mathutils import Vector, Matrix

# Output ditulis di folder yang sama dengan skrip ini (bukan path absolut),
# supaya jalan di mesin mana pun (lokal maupun GitHub Actions).
OUT = os.path.dirname(os.path.abspath(__file__))
FRAMES_DIR = os.path.join(OUT, "turntable_frames")
os.makedirs(FRAMES_DIR, exist_ok=True)

scene = bpy.context.scene
arm_obj = bpy.data.objects.get("RigKotak")
assert arm_obj is not None, "Armature RigKotak tidak ditemukan"

# ----------------------------------------------------------------------------
# Scene: EEVEE, dunia, cahaya, lantai, kamera
# ----------------------------------------------------------------------------
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.film_transparent = False
eevee = scene.eevee
if hasattr(eevee, 'taa_render_samples'):
    eevee.taa_render_samples = 32

world = bpy.data.worlds.new("World")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.62, 0.78, 0.95, 1.0)
bg.inputs["Strength"].default_value = 0.5
scene.world = world

def make_material(name, color, roughness=0.9):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        try:
            bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
        except Exception:
            pass
        try:
            bsdf.inputs["Roughness"].default_value = roughness
        except Exception:
            pass
    return mat

# Lantai abu-abu terang, sedikit di bawah z=0 agar tidak z-fighting.
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.001))
ground = bpy.context.active_object
ground.name = "Lantai"
ground.data.materials.append(make_material("Lantai", (0.82, 0.82, 0.82), 0.95))

def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

# Matahari dari depan-kanan-atas. (Nilai awal 3.0 membuat warna tercuci
# terlalu terang di EEVEE software; diturunkan setelah cek render hero.)
sun_data = bpy.data.lights.new("Matahari", type='SUN')
sun_data.energy = 1.2
sun = bpy.data.objects.new("Matahari", sun_data)
bpy.context.collection.objects.link(sun)
sun.location = (2.5, 3.0, 4.0)
look_at(sun, (0, 0, 0.8))

# Lampu isi dari depan-kiri.
fill_data = bpy.data.lights.new("Isi", type='AREA')
fill_data.energy = 80.0
fill_data.shape = 'DISK'
fill_data.size = 2.0
fill = bpy.data.objects.new("Isi", fill_data)
bpy.context.collection.objects.link(fill)
fill.location = (-2.5, 2.5, 2.0)
look_at(fill, (0, 0, 0.8))

# Kamera depan (karakter menghadap +Y).
cam_data = bpy.data.cameras.new("Kamera")
cam = bpy.data.objects.new("Kamera", cam_data)
bpy.context.collection.objects.link(cam)
cam.location = (0, 3.2, 1.05)
look_at(cam, (0, 0, 0.82))
scene.camera = cam

def render_to(path, res_x, res_y):
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"[render] {path} ({res_x}x{res_y})")

# ----------------------------------------------------------------------------
# Helper pose: arahkan tulang ke arah target (ruang armature), dengan
# memperhitungkan orientasi istirahat tulang & pose tulang induk.
# ----------------------------------------------------------------------------
def set_bone_direction(bone_name, target_dir):
    bpy.context.view_layer.update()
    bone = arm_obj.data.bones[bone_name]
    pb = arm_obj.pose.bones[bone_name]
    R_rest = bone.matrix_local.to_3x3()
    if bone.parent:
        parent_pb = arm_obj.pose.bones[bone.parent.name]
        R_parent_final = parent_pb.matrix.to_3x3()
        R_parent_rest = bone.parent.matrix_local.to_3x3()
        R_local_rest = R_parent_rest.inverted() @ R_rest
    else:
        R_parent_final = Matrix.Identity(3)
        R_local_rest = R_rest
    A = R_parent_final @ R_local_rest
    v = A.inverted() @ Vector(target_dir)
    v.normalize()
    R = Vector((0.0, 1.0, 0.0)).rotation_difference(v)
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = R
    bpy.context.view_layer.update()

def clear_pose():
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.location = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()

# Mode render dari argumen setelah "--": hero | pose | turntable | all
# (default: all). Dipakai agar perbaikan bisa dicek dulu dengan 1-2 frame
# sebelum render turntable 24 frame yang lambat di EEVEE software.
import sys
_argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODE = _argv[0] if _argv else "all"
print(f"[render] mode: {MODE}")

# ----------------------------------------------------------------------------
# 1) Hero: pose istirahat, tampak depan
# ----------------------------------------------------------------------------
clear_pose()
if MODE in ("hero", "all"):
    render_to(os.path.join(OUT, "roblox-hero.png"), 720, 1280)

# ----------------------------------------------------------------------------
# 2) Pose tes: lengan kanan terangkat setinggi bahu (mendatar ke kanan),
#    kaki kiri maju dengan lutut tertekuk.
# ----------------------------------------------------------------------------
if MODE in ("pose", "all"):
    # Kamera dimundurkan agar lengan yang terangkat tetap masuk frame.
    cam.location = (0, 4.5, 1.1)
    look_at(cam, (0, 0, 0.8))
    set_bone_direction("upper_arm.R", (1, 0, 0))
    set_bone_direction("forearm.R", (1, 0, 0))
    set_bone_direction("hand.R", (1, 0, 0))
    set_bone_direction("thigh.L", (0, 0.6, -0.8))
    set_bone_direction("shin.L", (0, 0.15, -0.985))
    set_bone_direction("foot.L", (0, 0.9, -0.45))
    render_to(os.path.join(OUT, "roblox-pose.png"), 720, 1280)
    print("[render] pose tes selesai")

# ----------------------------------------------------------------------------
# 3) Turntable: pose istirahat, putar armature 360 derajat, 24 frame
# ----------------------------------------------------------------------------
if MODE in ("turntable", "all"):
    # Kamera kembali ke framing hero untuk turntable.
    cam.location = (0, 3.2, 1.05)
    look_at(cam, (0, 0, 0.82))
    clear_pose()
    arm_obj.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    for i in range(24):
        arm_obj.rotation_euler = (0, 0, math.radians(i * 15.0))
        bpy.context.view_layer.update()
        render_to(os.path.join(FRAMES_DIR, f"frame_{i + 1:04d}.png"), 360, 640)
    arm_obj.rotation_euler = (0, 0, 0)
print("[render] SELESAI semua render")
