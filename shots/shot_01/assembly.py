"""Bangun adegan shot_01 untuk serial "Andai Saja" (karakter Roblox).

Dijalankan headless:
    blender -b --python shots/shot_01/assembly.py

Isi adegan (3 detik, 90 frame, 30 fps):
- Karakter Roblox di-append dari assets/characters/roblox/roblox-character.blend
- Lantai + langit cerah + pencahayaan 3 titik (key/fill/rim, EEVEE)
- Kamera 9:16 (720x1280) dolly-in pelan ke arah karakter (translasi nyata,
  bukan zoom) — mengikuti aturan kamera: kamera BERGERAK di dunia 3D.
- Gerakan karakter: lengan kanan terangkat menyapa (frame 1-45), tahan,
  turun kembali (60-90). Gerakan selaras narasi hook "ADA DUA KAMU di dunia!!"

Hasil: shots/shot_01/assembly.blend (siap dirender via scripts/render_range.py).
"""

import math
import os

import bpy
from mathutils import Vector

# Root proyek = dua level di atas folder skrip ini (shots/shot_01/).
# Semua path relatif terhadap root, supaya jalan di mesin mana pun.
BASE = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
CHAR_BLEND = os.path.join(BASE, "assets/characters/roblox/roblox-character.blend")
OUT_BLEND = os.path.join(BASE, "shots/shot_01/assembly.blend")

FPS = 30
FRAMES = 90  # 3 detik


def look_at(obj, target):
    """Arahkan objek (kamera/lampu) ke satu titik."""
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # ------------------------------------------------------------------
    # Karakter (append koleksi default dari file karakter)
    # ------------------------------------------------------------------
    # Append SEMUA objek karakter dari file karakter (file itu tidak punya
    # koleksi bernama — objeknya langsung di scene collection).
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
    # Lantai
    # ------------------------------------------------------------------
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Lantai"
    mat_floor = bpy.data.materials.new("LantaiMat")
    mat_floor.use_nodes = True
    bsdf = mat_floor.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.78, 0.78, 0.74, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.95
    floor.data.materials.append(mat_floor)

    # ------------------------------------------------------------------
    # Dunia: langit cerah
    # ------------------------------------------------------------------
    world = bpy.data.worlds.new("LangitCerah")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.62, 0.74, 0.88, 1.0)
    bg.inputs["Strength"].default_value = 0.5
    bpy.context.scene.world = world

    # ------------------------------------------------------------------
    # Pencahayaan (nilai disetel dari hasil cek render karakter)
    # ------------------------------------------------------------------
    # Matahari lembut dari kiri-atas-depan
    bpy.ops.object.light_add(type="SUN", location=(-3, 3, 5))
    sun = bpy.context.active_object
    sun.name = "Matahari"
    sun.data.energy = 1.2
    look_at(sun, (0, 0, 1.0))

    # Key: Area besar dari kiri-depan
    bpy.ops.object.light_add(type="AREA", location=(-2.5, 3.5, 4))
    key = bpy.context.active_object
    key.name = "Key"
    key.data.energy = 80
    key.data.shape = "DISK"
    key.data.size = 3.0
    look_at(key, (0, 0, 1.0))

    # Fill tipis dari kanan-depan
    bpy.ops.object.light_add(type="AREA", location=(2.5, 3.0, 3))
    fill = bpy.context.active_object
    fill.name = "Fill"
    fill.data.energy = 30
    fill.data.shape = "DISK"
    fill.data.size = 2.0
    look_at(fill, (0, 0, 1.0))

    # Rim dari belakang-atas (memisahkan rambut gelap dari latar)
    bpy.ops.object.light_add(type="AREA", location=(0, -3, 3.5))
    rim = bpy.context.active_object
    rim.name = "Rim"
    rim.data.energy = 50
    rim.data.shape = "DISK"
    rim.data.size = 2.0
    look_at(rim, (0, 0, 1.2))

    # ------------------------------------------------------------------
    # Kamera 9:16 + dolly-in (translasi, bukan zoom)
    # v2e: kamera dimundurkan supaya tangan kanan yang terangkat di puncak
    # lambaian (frame 45) masuk penuh ke dalam frame. Lengan karakter v2
    # lebih lebar/panjang dari v1; kamera lama (3,9->3,1) memotong tangan di
    # tepi kiri frame.
    # Uji 4,5->3,7 MASIH memotong tangan (frame 45, y~4,1: tangan keluar
    # penuh dari tepi kiri). Uji 5,0->4,2 JUGA masih memotong (frame 45,
    # y~4,6: lengan keluar tepi kiri, tangan tak terlihat).
    # Penyebab sebenarnya: kamera still pose v2e yang membingkai lengan
    # penuh ternyata di y=6,5 (bukan 4,5 seperti dikira). Diukur langsung di
    # frame 45: ujung tulang hand.R ada di x=+1,128 (tangan + mesh sampai
    # ~x=1,23), sedangkan setengah lebar frame di y=4,6 hanya ~0,88
    # (35mm, sensor_fit VERTICAL, 9:16: setengah FOV horizontal ~10,9°).
    # Supaya tangan masuk penuh dengan margin, y frame 45 harus ~7,0.
    # Dolly digeser ke 7,4->6,6 (tetap 0,8 unit); karakter memang jadi lebih
    # kecil di frame (~33% tinggi frame di frame 1) tapi tetap terbaca —
    # mirip still pose v2e. Kepala/kaki tetap masuk frame.
    # ------------------------------------------------------------------
    bpy.ops.object.camera_add(location=(0, 7.4, 1.2))
    cam = bpy.context.active_object
    cam.name = "KameraUtama"
    cam.data.lens = 35
    # Sensor fit VERTICAL: tanpa ini, mode AUTO memakai lebar sensor (36mm)
    # untuk sisi terpanjang sehingga karakter terlihat kecil di frame 9:16.
    cam.data.sensor_fit = "VERTICAL"
    bpy.context.scene.camera = cam
    look_at(cam, (0, 0, 0.8))

    # Dolly-in pelan: y 7,4 -> 6,6 selama 90 frame.
    # Bidik ke tengah badan (z=0.8) supaya kepala dan kaki sama-sama masuk.
    cam.location = (0, 7.4, 1.2)
    cam.keyframe_insert(data_path="location", frame=1)
    cam.location = (0, 6.6, 1.2)
    cam.keyframe_insert(data_path="location", frame=FRAMES)

    # ------------------------------------------------------------------
    # Animasi karakter: lengan kanan menyapa
    # upper_arm.R diputar di sumbu lokal Z; -90 derajat = lengan ke samping
    # kanan (tanda + malah menyilang ke dada — sudah dites dan salah).
    # ------------------------------------------------------------------
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    # Lengan atas keluar 60 derajat, lengan bawah menekuk 70 derajat lagi
    # -> pose melambai (tangan ke atas, bukan lurus mendatar yang keluar frame).
    upper = arm_obj.pose.bones["upper_arm.R"]
    fore = arm_obj.pose.bones["forearm.R"]
    upper.rotation_mode = "XYZ"
    fore.rotation_mode = "XYZ"

    for bone, angle in ((upper, 0), (fore, 0)):
        bone.rotation_euler = (0, 0, math.radians(angle))
        bone.keyframe_insert(data_path="rotation_euler", frame=1)
    for bone, angle in ((upper, -60), (fore, -70)):
        bone.rotation_euler = (0, 0, math.radians(angle))
        bone.keyframe_insert(data_path="rotation_euler", frame=45)
        bone.keyframe_insert(data_path="rotation_euler", frame=60)
    for bone, angle in ((upper, 0), (fore, 0)):
        bone.rotation_euler = (0, 0, math.radians(angle))
        bone.keyframe_insert(data_path="rotation_euler", frame=FRAMES)
    bpy.ops.object.mode_set(mode="OBJECT")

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
    scene.render.engine = "BLENDER_EEVEE"  # Blender 5.x (4.2 memakai BLENDER_EEVEE_NEXT)
    scene.render.image_settings.file_format = "PNG"

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print(f"[assembly] SELESAI, tersimpan: {OUT_BLEND}")


if __name__ == "__main__":
    main()
