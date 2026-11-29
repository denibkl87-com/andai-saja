"""Bangun adegan scene_01 "Kertas Terbang" — 1. Angin Sore di Kamar (360 frame, 12 dtk).

Dijalankan headless:
    blender -b --python shots/scene_01/assembly.py

Isi adegan (pola shots/shot_01/assembly.py, karakter v2f TIDAK diubah):
- Karakter Roblox di-append dari assets/characters/roblox/roblox-character.blend
- Set kamar: lantai kayu 8x8, dinding belakang (y=-1,5) berlubang jendela
  + dinding kiri, meja kayu kecil di bawah jendela, karpet, cahaya sore.
- Kertas kuning di atas meja -> bergetar (90-150) -> terbang diagonal ke
  jendela sambil berputar (150-270) -> keluar jendela.
- Karakter di (0,4, 0,2), rotation_z 150 derajat (menghadap jendela, 3/4
  membelakangi kamera): melihat kertas -> kepala mengikuti kertas ->
  menoleh kaget (270-285) -> berbalik (285-310) -> lompat kecil (305-330)
  + 2 langkah cepat ke +Y (330-360).
- Kamera 9:16 (720x1280) medium shot dolly-in pelan (0,7,4,1,2)->(0,6,8,1,2),
  bidik (0,0,0,8). Akhir dolly 6,8 (rancangan 6,6) + langkah ke y=0,8
  (rancangan 0,9): koreksi teknis kecil supaya lengan tidak keluar frame.

Hasil: shots/scene_01/assembly.blend (siap dirender via scripts/render_range.py).
"""

import math
import os

import bpy
from mathutils import Vector

# Root proyek = dua level di atas folder skrip ini (shots/scene_01/).
BASE = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
CHAR_BLEND = os.path.join(BASE, "assets/characters/roblox/roblox-character.blend")
OUT_BLEND = os.path.join(BASE, "shots/scene_01/assembly.blend")

FPS = 30
FRAMES = 360  # 12 detik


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


def pose_bone_loc(arm, name, loc, frame):
    """Setel lokasi satu tulang (ruang pose) + keyframe."""
    b = arm.pose.bones[name]
    b.location = loc
    b.keyframe_insert(data_path="location", frame=frame)


def _all_fcurves(action):
    """Kumpulkan semua fcurve (Blender 5.x: action berlapis;
    strip.channelbag() adalah method, harus dipanggil)."""
    fcurves = []
    for layer in getattr(action, "layers", []):
        for strip in getattr(layer, "strips", []):
            cb = None
            try:
                cb = strip.channelbag()
            except Exception:
                cb = getattr(strip, "channelbag", None)
            if cb is not None and hasattr(cb, "fcurves"):
                try:
                    fcurves.extend(list(cb.fcurves))
                except Exception:
                    pass
    return fcurves


def set_linear(anim_obj, name_substrings):
    """Ubah semua keyframe fcurve yang cocok jadi interpolasi LINEAR."""
    if anim_obj.animation_data is None or anim_obj.animation_data.action is None:
        return
    for fc in _all_fcurves(anim_obj.animation_data.action):
        for sub in name_substrings:
            if sub in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
                break


def key_obj_loc(obj, loc, frame):
    obj.location = loc
    obj.keyframe_insert(data_path="location", frame=frame)


def key_obj_rot(obj, euler_deg, frame):
    obj.rotation_euler = (
        math.radians(euler_deg[0]),
        math.radians(euler_deg[1]),
        math.radians(euler_deg[2]),
    )
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)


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

    # ------------------------------------------------------------------
    # Set kamar: lantai kayu (papan selang-seling), karpet, dinding
    # belakang berlubang jendela + dinding kiri, meja di bawah jendela.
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

    # ------------------------------------------------------------------
    # Kertas kuning (0,16 x 0,22, tipis 0,005, tergeletak di atas meja)
    # ------------------------------------------------------------------
    kertas = add_box(
        "KertasKuning", (-1.2, -1.05, 0.75), (0.16, 0.22, 0.005), kuning_kertas
    )
    # Diam di meja (frame 1-90).
    key_obj_loc(kertas, (-1.2, -1.05, 0.75), 1)
    key_obj_rot(kertas, (0, 0, 0), 1)
    key_obj_loc(kertas, (-1.2, -1.05, 0.75), 90)
    key_obj_rot(kertas, (0, 0, 0), 90)
    # Bergetar (frame 90-150): putar +-5 derajat + naik sedikit.
    for i, f in enumerate(range(100, 151, 10)):
        key_obj_rot(kertas, (3 if i % 2 == 0 else -3, 0, 5 if i % 2 == 0 else -5), f)
        key_obj_loc(kertas, (-1.2, -1.05, 0.76 if i % 2 == 0 else 0.75), f)
    # Terbang diagonal ke jendela sambil berputar (frame 150-270).
    key_obj_loc(kertas, (-1.2, -1.05, 0.78), 150)
    key_obj_loc(kertas, (-1.2, -1.25, 1.10), 190)
    key_obj_loc(kertas, (-1.2, -1.45, 1.50), 230)
    key_obj_loc(kertas, (-1.2, -2.00, 1.75), 270)
    key_obj_rot(kertas, (0, 0, 0), 150)
    key_obj_rot(kertas, (720, 0, 180), 270)
    # Lanjut keluar jendela (frame 270-330), lalu diam di luar.
    key_obj_loc(kertas, (-1.2, -2.60, 1.90), 300)
    key_obj_loc(kertas, (-1.2, -3.20, 2.00), 330)
    key_obj_loc(kertas, (-1.2, -3.20, 2.00), 360)
    set_linear(kertas, ["rotation_euler"])

    # ------------------------------------------------------------------
    # Dunia: langit sore hangat (terlihat lewat jendela)
    # ------------------------------------------------------------------
    world = bpy.data.worlds.new("SoreKamar")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.95, 0.62, 0.38, 1.0)
    bg.inputs["Strength"].default_value = 0.55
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
    look_at(rim, (0.4, 0.2, 1.0))

    # ------------------------------------------------------------------
    # Kamera 9:16 + dolly-in pelan (translasi, bukan zoom)
    # ------------------------------------------------------------------
    bpy.ops.object.camera_add(location=(0, 7.4, 1.2))
    cam = bpy.context.active_object
    cam.name = "KameraUtama"
    cam.data.lens = 35
    cam.data.sensor_fit = "VERTICAL"
    bpy.context.scene.camera = cam
    look_at(cam, (0, 0, 0.8))

    key_obj_loc(cam, (0, 7.4, 1.2), 1)
    # Akhir dolly 6,8 (bukan 6,6 rancangan): cek framing menunjukkan ujung
    # lengan keluar 2% dari tepi kiri frame di frame 360 kalau 6,6.
    key_obj_loc(cam, (0, 6.8, 1.2), FRAMES)

    # ------------------------------------------------------------------
    # Animasi karakter
    # Sumbu tulang (diukur dari file karakter): tulang vertikal
    # (spine/head) X=dunia +X, Y=dunia +Z, Z=dunia -Y; tulang menurun
    # (lengan/kaki) X=dunia +X, Y=dunia -Z, Z=dunia +Y (depan).
    # -> ayun depan/belakang = rotasi X; ayun samping = rotasi Z;
    #    angguk = kepala rotasi X negatif; toleh = kepala rotasi Y.
    # ------------------------------------------------------------------
    # Posisi + hadap awal: (0,4, 0,2), rotation_z 150 derajat (menghadap
    # jendela, 3/4 membelakangi kamera).
    arm_obj.location = (0.4, 0.2, 0)
    arm_obj.rotation_euler = (0, 0, math.radians(150))
    arm_obj.keyframe_insert(data_path="location", frame=1)
    arm_obj.keyframe_insert(data_path="rotation_euler", frame=1)
    arm_obj.keyframe_insert(data_path="location", frame=330)
    arm_obj.keyframe_insert(data_path="rotation_euler", frame=285)
    # Berbalik menghadap kamera (285-310), lalu 2 langkah cepat ke +Y.
    # Langkah berakhir di y=0,8 (bukan 0,9 rancangan) supaya ujung lengan
    # tidak keluar frame di akhir dolly.
    arm_obj.rotation_euler = (0, 0, 0)
    arm_obj.keyframe_insert(data_path="rotation_euler", frame=310)
    arm_obj.location = (0.4, 0.5, 0)
    arm_obj.keyframe_insert(data_path="location", frame=345)
    arm_obj.location = (0.4, 0.8, 0)
    arm_obj.keyframe_insert(data_path="location", frame=360)

    # Kepala mengikuti kertas -> menoleh kaget -> hadap kamera.
    for f, ang in (
        (1, (-15, -20, 0)),
        (90, (-14, -18, 0)),
        (150, (-8, -15, 0)),
        (210, (0, -12, 0)),
        (270, (5, -11, 0)),
        (285, (2, 25, 0)),
        (310, (0, 0, 0)),
        (360, (-3, 0, 0)),
    ):
        pose_bone(arm_obj, "head", ang, f)

    # Tulang punggung: tegak lalu condong ke depan saat berlari.
    for f, ang in ((1, (-3, 0, 0)), (270, (-3, 0, 0)), (310, (-6, 0, 0)), (360, (-8, 0, 0))):
        pose_bone(arm_obj, "spine", ang, f)

    # Lompat kecil (tulang root naik, frame 305-330).
    pose_bone_loc(arm_obj, "root", (0, 0, 0), 305)
    pose_bone_loc(arm_obj, "root", (0, 0, 0.12), 318)
    pose_bone_loc(arm_obj, "root", (0, 0, 0), 330)

    # Lengan: diam, lalu sedikit membuka saat berbalik, lalu ayun langkah.
    for bone, frames_ang in (
        ("upper_arm.L", ((1, (0, 0, 0)), (285, (0, 0, 12)), (310, (0, 0, 0)),
                          (330, (20, 0, 0)), (345, (-20, 0, 0)), (360, (20, 0, 0)))),
        ("upper_arm.R", ((1, (0, 0, 0)), (285, (0, 0, -12)), (310, (0, 0, 0)),
                          (330, (-20, 0, 0)), (345, (20, 0, 0)), (360, (-20, 0, 0)))),
        ("forearm.L", ((1, (0, 0, 0)), (330, (20, 0, 0)), (345, (20, 0, 0)), (360, (20, 0, 0)))),
        ("forearm.R", ((1, (0, 0, 0)), (330, (20, 0, 0)), (345, (20, 0, 0)), (360, (20, 0, 0)))),
    ):
        for f, ang in frames_ang:
            pose_bone(arm_obj, bone, ang, f)

    # Kaki: 2 langkah cepat (330-360).
    for bone, frames_ang in (
        ("thigh.L", ((330, (0, 0, 0)), (338, (30, 0, 0)), (345, (-30, 0, 0)),
                      (352, (30, 0, 0)), (360, (-30, 0, 0)))),
        ("thigh.R", ((330, (0, 0, 0)), (338, (-30, 0, 0)), (345, (30, 0, 0)),
                      (352, (-30, 0, 0)), (360, (30, 0, 0)))),
        ("shin.L", ((330, (-20, 0, 0)), (338, (-15, 0, 0)), (345, (-60, 0, 0)),
                    (352, (-15, 0, 0)), (360, (-60, 0, 0)))),
        ("shin.R", ((330, (-20, 0, 0)), (338, (-60, 0, 0)), (345, (-15, 0, 0)),
                    (352, (-60, 0, 0)), (360, (-15, 0, 0)))),
    ):
        for f, ang in frames_ang:
            pose_bone(arm_obj, bone, ang, f)
    set_linear(arm_obj, ["thigh.L", "thigh.R", "shin.L", "shin.R",
                         "upper_arm.L", "upper_arm.R"])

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
