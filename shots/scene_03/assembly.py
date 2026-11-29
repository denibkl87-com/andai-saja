"""Bangun adegan scene_03 "Kertas Terbang" — 3. Berhenti di Taman Kecil (330 frame, 11 dtk).

Dijalankan headless:
    blender -b --python shots/scene_03/assembly.py

Isi adegan (pola shots/shot_01/assembly.py, karakter v2f TIDAK diubah):
- Karakter Roblox di-append dari assets/characters/roblox/roblox-character.blend
- Set taman: rumput hijau 16x16, 3 semak, 2 pohon, bunga, langit jingga sunset.
- Karakter berdiri diam menghadap kamera: bahu/lengan turun tanda lelah,
  kepala menunduk ~12 derajat (frame 120-200) lalu menegak pelan (200-300).
- Kamera slow pan tipis (x -0,4 -> +0,4) + dolly-in (0, 7,2, 1,3) -> (0, 6,0, 1,2).
- Kertas TIDAK ada di adegan ini.
- KOREKSI: dolly 7,2->6,0 (bukan 8,0->6,9 rancangan) — di 8,0 karakter hanya
  ~30% tinggi frame, emosi wajah tak terbaca, skala melompat dari adegan 2
  (~46%) dan ke adegan 4 (~50%). Semak/pohon/bunga dipindah dekat sumbu
  kamera (frame 9:16 sempit) supaya taman terbaca, bukan lapangan kosong.

TRANSISI (arahan Afif 2026-11-29): awal adegan ini menyambung akhir
adegan 2 (berhenti, menoleh +30 ke taman): kepala mulai +25 lalu kembali
ke depan, punggung mulai -3 lalu -6, lengan mulai netral lalu membuka.
Akhir adegan ini (tegak, lengan +-8, punggung -2, hadap kamera) = awal
adegan 4 (pose sama, beda lokasi) -> sambungan 3->4 pakai crossfade.
Assembly final pakai crossfade 10 frame di tiap sambungan (lihat laporan
tahap 2).

Hasil: shots/scene_03/assembly.blend (siap dirender via scripts/render_range.py).
"""

import math
import os

import bpy
from mathutils import Vector

BASE = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
CHAR_BLEND = os.path.join(BASE, "assets/characters/roblox/roblox-character.blend")
OUT_BLEND = os.path.join(BASE, "shots/scene_03/assembly.blend")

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


def add_tree(name, x, y, trunk_h=1.4, crown_r=1.0):
    """Pohon sederhana: batang silinder + tajuk icosphere."""
    bpy.ops.mesh.primitive_cylinder_add(
        radius=0.14, depth=trunk_h, location=(x, y, trunk_h / 2)
    )
    trunk = bpy.context.active_object
    trunk.name = name + "Batang"
    trunk.data.materials.append(bpy.data.materials["BatangPohon"])
    bpy.ops.mesh.primitive_ico_sphere_add(
        subdivisions=2, radius=crown_r, location=(x, y, trunk_h + crown_r * 0.7)
    )
    crown = bpy.context.active_object
    crown.name = name + "Tajuk"
    crown.data.materials.append(bpy.data.materials["Daun"])
    return trunk, crown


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
    rumput = make_material("Rumput", (0.30, 0.55, 0.25), 0.95)
    batang_mat = make_material("BatangPohon", (0.35, 0.22, 0.12), 0.9)
    daun_mat = make_material("Daun", (0.25, 0.52, 0.22), 0.9)
    semak_mat = make_material("Semak", (0.20, 0.45, 0.20), 0.9)
    bunga_pink = make_material("BungaPink", (0.95, 0.55, 0.65), 0.7)
    bunga_kuning = make_material("BungaKuning", (0.98, 0.8, 0.25), 0.7)
    bunga_putih = make_material("BungaPutih", (0.95, 0.95, 0.9), 0.7)

    # ------------------------------------------------------------------
    # Set taman: rumput 16x16, 3 semak, 2 pohon, bunga
    # ------------------------------------------------------------------
    bpy.ops.mesh.primitive_plane_add(size=16, location=(0, 0, -0.01))
    ground = bpy.context.active_object
    ground.name = "RumputTaman"
    ground.data.materials.append(rumput)

    # Semak & pohon diletakkan DEKAT sumbu kamera (sumbu Y) supaya masuk
    # frame 9:16 yang sempit — properti di |x| > 2 tidak terlihat sama sekali
    # (cek still frame 1 versi lama: taman terbaca sebagai lapangan kosong).
    for name, (x, y, r) in (
        ("Semak1", (-1.3, -3.5, 0.8)),
        ("Semak2", (1.2, -2.5, 0.9)),
        ("Semak3", (0.9, -5.0, 0.7)),
    ):
        bpy.ops.mesh.primitive_ico_sphere_add(
            subdivisions=2, radius=r, location=(x, y, r * 0.7)
        )
        bush = bpy.context.active_object
        bush.name = name
        bush.scale = (1, 1, 0.75)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bush.data.materials.append(semak_mat)

    add_tree("Pohon1", -1.8, -4.5)
    add_tree("Pohon2", 1.9, -3.5)

    for name, (x, y), mat in (
        ("Bunga1", (0.8, -1.5), bunga_pink),
        ("Bunga2", (-0.7, -2.5), bunga_kuning),
        ("Bunga3", (1.0, -3.5), bunga_putih),
        ("Bunga4", (-1.0, -1.0), bunga_pink),
        ("Bunga5", (0.5, -4.0), bunga_kuning),
    ):
        bpy.ops.mesh.primitive_cylinder_add(
            radius=0.02, depth=0.3, location=(x, y, 0.15)
        )
        stem = bpy.context.active_object
        stem.name = name + "Batang"
        stem.data.materials.append(batang_mat)
        bpy.ops.mesh.primitive_ico_sphere_add(
            subdivisions=1, radius=0.09, location=(x, y, 0.32)
        )
        bloom = bpy.context.active_object
        bloom.name = name
        bloom.data.materials.append(mat)

    # ------------------------------------------------------------------
    # Dunia: langit jingga sunset
    # ------------------------------------------------------------------
    world = bpy.data.worlds.new("SunsetTaman")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (1.0, 0.50, 0.22, 1.0)
    bg.inputs["Strength"].default_value = 0.8
    bpy.context.scene.world = world

    # ------------------------------------------------------------------
    # Pencahayaan: matahari senja rendah + 3-point hangat
    # ------------------------------------------------------------------
    bpy.ops.object.light_add(type="SUN", location=(-5, 3, 2.5))
    sun = bpy.context.active_object
    sun.name = "MatahariSenja"
    sun.data.energy = 2.0
    sun.data.color = (1.0, 0.55, 0.25)
    look_at(sun, (0, 0, 1.0))

    bpy.ops.object.light_add(type="AREA", location=(2, 4, 3))
    key = bpy.context.active_object
    key.name = "Key"
    key.data.energy = 60
    key.data.shape = "DISK"
    key.data.size = 3.0
    look_at(key, (0, 0, 1.0))

    bpy.ops.object.light_add(type="AREA", location=(-2.5, 3, 2.5))
    fill = bpy.context.active_object
    fill.name = "Fill"
    fill.data.energy = 25
    fill.data.shape = "DISK"
    fill.data.size = 2.0
    look_at(fill, (0, 0, 1.0))

    bpy.ops.object.light_add(type="AREA", location=(0, -3, 3))
    rim = bpy.context.active_object
    rim.name = "Rim"
    rim.data.energy = 45
    rim.data.shape = "DISK"
    rim.data.size = 2.0
    look_at(rim, (0, 0, 1.2))

    # ------------------------------------------------------------------
    # Kamera slow pan + dolly-in pelan. Dolly 7,2 -> 6,0 (bukan 8,0 -> 6,9):
    # di 8,0 karakter hanya ~30% tinggi frame (wide shot) — emosi wajah tidak
    # terbaca dan skala melompat dari adegan 2 (~46%) dan ke adegan 4 (~50%).
    # Di 6,0 karakter ~41%.
    bpy.ops.object.camera_add(location=(-0.4, 7.2, 1.3))
    cam = bpy.context.active_object
    cam.name = "KameraUtama"
    cam.data.lens = 35
    cam.data.sensor_fit = "VERTICAL"
    bpy.context.scene.camera = cam
    look_at(cam, (0, 0, 0.9))

    # Kamera slow pan + dolly-in pelan. Rotasi ikut di-keyframe (bidik ulang
    # ke karakter di tiap ujung): kalau hanya lokasi yang di-keyframe,
    # karakter melayang ke tepi kanan frame di akhir (cek framing: NDC 1,07).
    # PENTING: samakan cabang Euler keyframe akhir dengan keyframe awal
    # (selisih tiap sumbu <= 180 derajat) — look_at di kedua ujung bisa
    # menghasilkan Z -177 derajat vs +176 derajat (orientasi sama, beda
    # 353 derajat) dan interpolasi memutar kamera 180 derajat di tengah
    # adegan (frame tengah jadi langit kosong; still frame 165 membuktikan).
    cam.location = (-0.4, 7.2, 1.3)
    look_at(cam, (0, 0, 0.9))
    rot_awal = tuple(cam.rotation_euler)
    cam.keyframe_insert(data_path="location", frame=1)
    cam.keyframe_insert(data_path="rotation_euler", frame=1)
    cam.location = (0.4, 6.0, 1.2)
    look_at(cam, (0, 0, 0.9))
    for i in range(3):
        while cam.rotation_euler[i] - rot_awal[i] > math.pi:
            cam.rotation_euler[i] -= 2 * math.pi
        while cam.rotation_euler[i] - rot_awal[i] < -math.pi:
            cam.rotation_euler[i] += 2 * math.pi
    cam.keyframe_insert(data_path="location", frame=FRAMES)
    cam.keyframe_insert(data_path="rotation_euler", frame=FRAMES)

    # ------------------------------------------------------------------
    # Animasi karakter: berdiri diam menghadap kamera, lelah lalu menegak
    # Sumbu tulang: angguk = kepala rotasi X negatif; toleh = rotasi Y.
    # ------------------------------------------------------------------
    arm_obj.location = (0, 0, 0)
    arm_obj.rotation_euler = (0, 0, 0)
    arm_obj.keyframe_insert(data_path="location", frame=1)
    arm_obj.keyframe_insert(data_path="rotation_euler", frame=1)

    # Lengan: mulai netral (sama dengan akhir adegan 2) lalu membuka sedikit
    # tanda lelah (transisi adegan 2->3 mulus).
    for bone, a0, a1 in (("upper_arm.L", (0, 0, 0), (0, 0, 8)),
                         ("upper_arm.R", (0, 0, 0), (0, 0, -8))):
        pose_bone(arm_obj, bone, a0, 1)
        pose_bone(arm_obj, bone, a1, 60)
        pose_bone(arm_obj, bone, a1, FRAMES)
    # Tulang punggung: mulai hampir tegak (akhir adegan 2: 0 derajat) lalu
    # membungkuk sedikit (-6) saat menunduk, menegak (-2) di akhir.
    for f, ang in ((1, (-3, 0, 0)), (120, (-6, 0, 0)), (200, (-6, 0, 0)),
                   (300, (-2, 0, 0)), (330, (-2, 0, 0))):
        pose_bone(arm_obj, "spine", ang, f)
    # Kepala: mulai menoleh +25 derajat (sama dengan akhir adegan 2: menengok
    # ke taman) lalu perlahan kembali ke depan sambil menunduk (120-200),
    # menegak pelan (200-300). Transisi adegan 2->3: arah hadap konsisten.
    for f, ang in ((1, (0, 25, 0)), (60, (-4, 15, 0)), (120, (-12, 0, 0)),
                   (200, (-12, 5, 0)), (300, (0, 0, 0)), (330, (0, 0, 0))):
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
