"""Bangun adegan scene_04 "Kertas Terbang" — 4. Pesan yang Selalu Ada (330 frame, 11 dtk).

Dijalankan headless:
    blender -b --python shots/scene_04/assembly.py

Isi adegan (pola shots/shot_01/assembly.py, karakter v2f TIDAK diubah):
- Karakter Roblox di-append dari assets/characters/roblox/roblox-character.blend
- Set kamar SAMA dengan scene_01 + cermin di dinding belakang dekat meja,
  kertas kuning kecil menempel di cermin.
- Karakter berdiri tegak dekat jendela/meja menghadap kamera, mengangguk
  pelan sekali di akhir (kepala turun ~10 derajat dan kembali, frame ~300-330).
- Kamera very slow dolly-in ke medium close-up (0, 6,4, 1,15) -> (0, 5,4, 1,1),
  bidik (0,0,0,85); berhenti di y=5,4 supaya kepala + sepatu putih tetap
  masuk safe zone.

Hasil: shots/scene_04/assembly.blend (siap dirender via scripts/render_range.py).
"""

import math
import os

import bpy
from mathutils import Vector

BASE = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
CHAR_BLEND = os.path.join(BASE, "assets/characters/roblox/roblox-character.blend")
OUT_BLEND = os.path.join(BASE, "shots/scene_04/assembly.blend")

FPS = 30
FRAMES = 330  # 11 detik


def look_at(obj, target):
    """Arahkan objek (kamera/lampu) ke satu titik."""
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def make_material(name, color, roughness=0.8, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def add_box(name, center, size, material):
    """Kotak 1x1x1 lalu diatur dimensinya; scale di-apply agar bersih."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center)
    obj = bpy.context.active_object
    obj.name = name
    obj.dimensions = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material is not None:
        obj.data.materials.append(material)
    return obj


def pose_bone(arm, name, euler_deg, frame):
    """Setel rotasi satu tulang (derajat, ruang lokal tulang) + keyframe."""
    b = arm.pose.bones[name]
    b.rotation_mode = "XYZ"
    b.rotation_euler = (
        math.radians(euler_deg[0]),
        math.radians(euler_deg[1]),
        math.radians(euler_deg[2]),
    )
    b.keyframe_insert(data_path="rotation_euler", frame=frame)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # ------------------------------------------------------------------
    # Karakter (append semua objek dari file karakter v2f)
    # ------------------------------------------------------------------
    with bpy.data.libraries.load(CHAR_BLEND, link=False) as (data_from, data_to):
        data_to.objects = list(data_from.objects)
    for obj in data_to.objects:
        if obj is not None:
            bpy.context.scene.collection.objects.link(obj)
    arm_obj = bpy.data.objects.get("RigKotak")
    if arm_obj is None:
        raise RuntimeError("RigKotak tidak ditemukan setelah append karakter")
    print(f"[assembly] karakter masuk: {arm_obj.name}")

    # ------------------------------------------------------------------
    # Material set
    # ------------------------------------------------------------------
    kayu_a = make_material("KayuA", (0.42, 0.28, 0.16), 0.8)
    kayu_b = make_material("KayuB", (0.50, 0.34, 0.20), 0.8)
    kayu_gelap = make_material("KayuGelap", (0.35, 0.22, 0.12), 0.8)
    dinding_mat = make_material("DindingKrem", (0.92, 0.88, 0.80), 0.9)
    putih = make_material("Putih", (0.95, 0.95, 0.95), 0.7)
    karpet_mat = make_material("Karpet", (0.55, 0.22, 0.18), 0.95)
    kuning_kertas = make_material("KertasKuning", (0.98, 0.80, 0.10), 0.6)
    cermin_mat = make_material("Cermin", (0.85, 0.90, 0.95), 0.08, metallic=0.9)

    # ------------------------------------------------------------------
    # Set kamar (sama dengan scene_01) + cermin + kertas di cermin
    # ------------------------------------------------------------------
    for i in range(16):
        add_box(
            f"LantaiPapan{i:02d}",
            (-3.75 + i * 0.5, 0, -0.025),
            (0.5, 8, 0.05),
            kayu_a if i % 2 == 0 else kayu_b,
        )
    add_box("Karpet", (0.4, 0.9, 0.01), (2.2, 1.6, 0.02), karpet_mat)

    # Dinding belakang (y=-1,5), lubang jendela x -1,9..-0,5, z 1,1..2,1.
    add_box("DindingBelakangKiri", (-2.2, -1.5, 1.5), (0.6, 0.15, 3.0), dinding_mat)
    add_box("DindingBelakangKanan", (1.0, -1.5, 1.5), (3.0, 0.15, 3.0), dinding_mat)
    add_box("DindingBawahJendela", (-1.2, -1.5, 0.55), (1.4, 0.15, 1.1), dinding_mat)
    add_box("DindingAtasJendela", (-1.2, -1.5, 2.55), (1.4, 0.15, 0.9), dinding_mat)
    # Dinding kiri (x=-2,5).
    add_box("DindingKiri", (-2.5, 1.25, 1.5), (0.15, 5.5, 3.0), dinding_mat)

    # Bingkai jendela putih + kusen silang + ambang.
    add_box("JendelaKiri", (-1.95, -1.5, 1.6), (0.08, 0.2, 1.1), putih)
    add_box("JendelaKanan", (-0.45, -1.5, 1.6), (0.08, 0.2, 1.1), putih)
    add_box("JendelaAtas", (-1.2, -1.5, 2.12), (1.58, 0.2, 0.08), putih)
    add_box("JendelaAmbang", (-1.2, -1.45, 1.08), (1.58, 0.28, 0.08), putih)
    add_box("JendelaTiang", (-1.2, -1.5, 1.6), (0.05, 0.18, 1.0), putih)
    add_box("JendelaPalang", (-1.2, -1.5, 1.6), (1.4, 0.18, 0.05), putih)

    # Meja kayu kecil di bawah jendela.
    add_box("MejaAtas", (-1.2, -1.05, 0.72), (0.9, 0.5, 0.05), kayu_gelap)
    for dx, dy in ((-0.4, -0.2), (0.4, -0.2), (-0.4, 0.2), (0.4, 0.2)):
        add_box(
            f"MejaKaki{dx:+.1f}{dy:+.1f}",
            (-1.2 + dx, -1.05 + dy, 0.36),
            (0.06, 0.06, 0.72),
            kayu_gelap,
        )

    # Cermin di dinding belakang, kanan jendela (bingkai putih + kaca).
    add_box("CerminBingkai", (0.8, -1.44, 1.5), (0.78, 0.03, 1.08), putih)
    add_box("CerminKaca", (0.8, -1.42, 1.5), (0.7, 0.04, 1.0), cermin_mat)
    # Kertas kuning kecil menempel di cermin (miring sedikit).
    kertas = add_box(
        "KertasKuning", (0.8, -1.385, 1.55), (0.16, 0.005, 0.22), kuning_kertas
    )
    kertas.rotation_euler = (0, 0, math.radians(5))

    # ------------------------------------------------------------------
    # Dunia: langit sore hangat (sedikit lebih terang dari scene_01)
    # ------------------------------------------------------------------
    world = bpy.data.worlds.new("SoreKamar")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.98, 0.70, 0.45, 1.0)
    bg.inputs["Strength"].default_value = 0.6
    bpy.context.scene.world = world

    # ------------------------------------------------------------------
    # Pencahayaan: matahari sore hangat lewat jendela + 3-point (pola shot_01)
    # ------------------------------------------------------------------
    bpy.ops.object.light_add(type="SUN", location=(-4, -3, 4))
    sun = bpy.context.active_object
    sun.name = "MatahariSore"
    sun.data.energy = 1.5
    sun.data.color = (1.0, 0.72, 0.45)
    look_at(sun, (-1.2, -1.0, 0.8))

    bpy.ops.object.light_add(type="AREA", location=(-2.5, 3.5, 4))
    key = bpy.context.active_object
    key.name = "Key"
    key.data.energy = 80
    key.data.shape = "DISK"
    key.data.size = 3.0
    look_at(key, (0, 0, 1.0))

    bpy.ops.object.light_add(type="AREA", location=(2.5, 3.0, 3))
    fill = bpy.context.active_object
    fill.name = "Fill"
    fill.data.energy = 30
    fill.data.shape = "DISK"
    fill.data.size = 2.0
    look_at(fill, (0, 0, 1.0))

    bpy.ops.object.light_add(type="AREA", location=(1.5, -1.0, 2.5))
    rim = bpy.context.active_object
    rim.name = "Rim"
    rim.data.energy = 40
    rim.data.shape = "DISK"
    rim.data.size = 2.0
    look_at(rim, (-0.3, 0.2, 1.0))

    # ------------------------------------------------------------------
    # Kamera very slow dolly-in ke medium close-up
    # ------------------------------------------------------------------
    bpy.ops.object.camera_add(location=(0, 6.4, 1.15))
    cam = bpy.context.active_object
    cam.name = "KameraUtama"
    cam.data.lens = 35
    cam.data.sensor_fit = "VERTICAL"
    bpy.context.scene.camera = cam
    look_at(cam, (0, 0, 0.85))

    cam.location = (0, 6.4, 1.15)
    cam.keyframe_insert(data_path="location", frame=1)
    cam.location = (0, 5.4, 1.1)
    cam.keyframe_insert(data_path="location", frame=FRAMES)

    # ------------------------------------------------------------------
    # Animasi karakter: berdiri tegak menghadap kamera, angguk sekali di akhir
    # ------------------------------------------------------------------
    arm_obj.location = (-0.3, 0.2, 0)
    arm_obj.rotation_euler = (0, 0, 0)
    arm_obj.keyframe_insert(data_path="location", frame=1)
    arm_obj.keyframe_insert(data_path="rotation_euler", frame=1)

    # Lengan santai di sisi badan, tulang punggung hampir tegak.
    for bone, ang in (("upper_arm.L", (0, 0, 8)), ("upper_arm.R", (0, 0, -8))):
        pose_bone(arm_obj, bone, ang, 1)
        pose_bone(arm_obj, bone, ang, FRAMES)
    pose_bone(arm_obj, "spine", (-2, 0, 0), 1)
    pose_bone(arm_obj, "spine", (-2, 0, 0), FRAMES)

    # Kepala: mengangguk pelan sekali di akhir (turun ~10 derajat, kembali).
    for f, ang in ((1, (0, 0, 0)), (290, (0, 0, 0)), (310, (-10, 0, 0)), (330, (0, 0, 0))):
        pose_bone(arm_obj, "head", ang, f)

    # ------------------------------------------------------------------
    # Pengaturan render (dipaksa di sini; render_range.py mengulanginya)
    # ------------------------------------------------------------------
    scene = bpy.context.scene
    scene.render.resolution_x = 720
    scene.render.resolution_y = 1280
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = FRAMES
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "PNG"

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print(f"[assembly] SELESAI, tersimpan: {OUT_BLEND}")


if __name__ == "__main__":
    main()
