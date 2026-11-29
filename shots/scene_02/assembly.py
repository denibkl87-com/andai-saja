"""Bangun adegan scene_02 "Kertas Terbang" — 2. Mengejar di Jalan Kecil (330 frame, 11 dtk).

Dijalankan headless:
    blender -b --python shots/scene_02/assembly.py

Isi adegan (pola shots/shot_01/assembly.py, karakter v2f TIDAK diubah):
- Karakter Roblox di-append dari assets/characters/roblox/roblox-character.blend
- Set jalan lurus: jalan abu-abu (lebar 4, panjang 30, sumbu Y), trotoar,
  2-3 rumah kotak + pohon, langit senja.
- Karakter lari kecil +Y (siklus lari 15 frame/siklus: thigh +-35 derajat,
  shin menekuk, lengan ayun berlawanan; kepala menoleh kiri-kanan;
  berhenti mendadak frame ~300, menengok ke taman).
- Kertas di depan karakter, meliuk sinus, berputar — menghilang di balik
  semak (frame ~315).
- Kamera tracking dari depan-samping, bergerak maju mengikuti karakter.

KOREKSI TEKNIS dari rancangan tahap 1 (dicatat di laporan tahap 2):
- Lari y -2 -> +10 (bukan +4): kecepatan badan harus cocok dengan
  siklus kaki 15 frame (langkah ~0,71 m/siklus -> ~1,4 m/dtk); jarak
  rancangan (6 unit/10 dtk = 0,6 m/dtk) membuat kaki selip di tanah.
- Kamera (x +1,5, y = karakter +5,8, z 1,3) bukan (x +2,2, y +2,0,
  z 1,1): dengan kamera rancangan, kertas di y = karakter +2,5 berada
  DI BELAKANG kamera (tak terlihat) dan lengan keluar frame (jarak hanya
  ~3 unit, lebar frame ~1,14 < lebar karakter 1,26). Kamera baru tetap
  depan-samping, wajah + bintang tetap terlihat, kertas masuk frame.
  Jarak ~6 unit: karakter ~55% lebar frame (medium shot, jalan terbaca).
  Cek still frame 1: kamera 4,66 unit masih terlalu dekat (karakter ~85%
  lebar frame, lengan di tepi) -> dimundurkan ke ~6 unit.
- Meliuk kertas: x = 0,65 +- 0,35 (bukan +-0,8): FOV horizontal 9:16
  sempit (setengah ~10,9 derajat), meliuk lebar keluar frame.
- Kertas TERBANG harus tegak (rotasi X ~90 derajat + goyang +-20 derajat,
  putar in-plane sumbu Z): kalau telentang (rotasi 0), kamera yang hampir
  sejajar hanya melihat tepinya yang 0,005 — kertas tak terlihat.
  Cek still frame 1: kertas tidak terlihat sama sekali.
- Lampu key/fill netral (putih) dan diparent ke armature supaya mengikuti
  karakter sepanjang lari; matahari senja dikurangi oranye-nya (1,0/0,7/
  0,45). Cek still frame 1: cahaya senja hangat membuat baju biru vivid
  terlihat hijau-kebiruan (teal).

TRANSISI (arahan Afif 2026-11-29): akhir adegan 1 -> awal adegan 2 matched
cut pada gerakan lari (fase siklus digeser PHASE0 supaya pose frame 1 =
pose akhir adegan 1; arah +Y, kamera depan, dan condong punggung -8 sama).
Akhir adegan 2 (berhenti, menoleh +30 ke taman) -> awal adegan 3 dijaga
di scene_03 (kepala mulai +25 lalu kembali ke depan). Assembly final
pakai crossfade 10 frame di tiap sambungan (lihat laporan tahap 2).

Hasil: shots/scene_02/assembly.blend (siap dirender via scripts/render_range.py).
"""

import math
import os

import bpy
from mathutils import Vector

BASE = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
CHAR_BLEND = os.path.join(BASE, "assets/characters/roblox/roblox-character.blend")
OUT_BLEND = os.path.join(BASE, "shots/scene_02/assembly.blend")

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


def add_tree(name, x, y, trunk_h=1.2, crown_r=0.8):
    """Pohon sederhana: batang silinder + tajuk icosphere."""
    bpy.ops.mesh.primitive_cylinder_add(
        radius=0.12, depth=trunk_h, location=(x, y, trunk_h / 2)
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


def add_house(name, x, y, w, d, h, wall_mat, roof_mat):
    """Rumah kotak + atap piramida + pintu + 2 jendela."""
    add_box(name + "Badan", (x, y, h / 2), (w, d, h), wall_mat)
    bpy.ops.mesh.primitive_cone_add(
        vertices=4, radius1=max(w, d) * 0.75, depth=1.2,
        location=(x, y, h + 0.6),
    )
    roof = bpy.context.active_object
    roof.name = name + "Atap"
    roof.rotation_euler = (0, 0, math.radians(45))
    roof.data.materials.append(roof_mat)
    # Pintu + jendela di sisi yang menghadap jalan (x menuju 0).
    face_x = x + (w / 2 + 0.03) if x < 0 else x - (w / 2 + 0.03)
    add_box(name + "Pintu", (face_x, y, 0.7),
            (0.06, 0.9, 1.4), bpy.data.materials["KayuGelap"])
    add_box(name + "Jendela1", (face_x, y - 0.8, 1.5),
            (0.06, 0.7, 0.7), bpy.data.materials["KacaJendela"])
    add_box(name + "Jendela2", (face_x, y + 0.8, 1.5),
            (0.06, 0.7, 0.7), bpy.data.materials["KacaJendela"])
    return roof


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
    aspal = make_material("Aspal", (0.35, 0.35, 0.38), 0.95)
    trotoar_mat = make_material("Trotoar", (0.60, 0.60, 0.58), 0.9)
    garis_mat = make_material("GarisJalan", (0.95, 0.95, 0.9), 0.8)
    batang_mat = make_material("BatangPohon", (0.35, 0.22, 0.12), 0.9)
    daun_mat = make_material("Daun", (0.22, 0.5, 0.2), 0.9)
    semak_mat = make_material("Semak", (0.20, 0.45, 0.20), 0.9)
    kuning_kertas = make_material("KertasKuning", (0.98, 0.80, 0.10), 0.6)
    kayu_gelap = make_material("KayuGelap", (0.35, 0.22, 0.12), 0.8)
    kaca_mat = make_material("KacaJendela", (0.75, 0.85, 0.9), 0.2)
    rumah_kuning = make_material("RumahKuning", (0.95, 0.85, 0.55), 0.9)
    rumah_biru = make_material("RumahBiru", (0.6, 0.75, 0.9), 0.9)
    rumah_pink = make_material("RumahPink", (0.95, 0.7, 0.7), 0.9)
    atap_mat = make_material("AtapRumah", (0.55, 0.25, 0.2), 0.85)

    # ------------------------------------------------------------------
    # Set jalan: rumput, jalan abu-abu, trotoar, garis tengah, rumah, pohon
    # ------------------------------------------------------------------
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -0.01))
    ground = bpy.context.active_object
    ground.name = "RumputTanah"
    ground.data.materials.append(rumput)

    add_box("Jalan", (0, 0, 0.02), (4, 30, 0.04), aspal)
    add_box("TrotoarKiri", (-2.6, 0, 0.04), (1.2, 30, 0.08), trotoar_mat)
    add_box("TrotoarKanan", (2.6, 0, 0.04), (1.2, 30, 0.08), trotoar_mat)
    for y in (-12, -8, -4, 0, 4, 8, 12):
        add_box(f"Garis{y:+d}", (0, y, 0.045), (0.15, 1.0, 0.012), garis_mat)

    add_house("Rumah1", -5.5, -6, 3.5, 3, 2.6, rumah_kuning, atap_mat)
    add_house("Rumah2", 5.5, 2, 3, 3, 2.4, rumah_biru, atap_mat)
    add_house("Rumah3", -5.5, 8, 3.2, 3, 2.8, rumah_pink, atap_mat)

    add_tree("Pohon1", 3.5, -10)
    add_tree("Pohon2", -3.5, -2)
    add_tree("Pohon3", 3.5, 6)
    add_tree("Pohon4", -3.5, 12)

    # Semak (satu di antaranya tempat kertas menghilang, frame ~315).
    for name, (x, y, r) in (
        ("Semak1", (-2.2, -8, 0.8)),
        ("Semak2", (-2.2, 5, 0.8)),
        ("SemakKertas", (2.0, 12.5, 0.9)),
    ):
        bpy.ops.mesh.primitive_ico_sphere_add(
            subdivisions=2, radius=r, location=(x, y, r * 0.7)
        )
        bush = bpy.context.active_object
        bush.name = name
        bush.scale = (1, 1, 0.75)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bush.data.materials.append(semak_mat)

    # ------------------------------------------------------------------
    # Kertas kuning: tegak menghadap kamera (rotasi X ~90 derajat + goyang),
    # meliuk di depan karakter, lalu masuk ke balik semak.
    # (Kalau telentang, kamera hanya melihat tepi 0,005 — tak terlihat.)
    # Meliuk di sisi kanan karakter (pusat x=1,0, amplitudo +-0,25) — kalau
    # pusatnya x=0,65 (tepat di sumbu kamera), kertas menutupi wajah dan
    # bintang dada di frame pembuka. Cek still frame 1 (versi lama).
    kertas = add_box(
        "KertasKuning", (1.0, 0.5, 1.2), (0.16, 0.22, 0.005), kuning_kertas
    )
    for f in range(1, 301, 15):
        cy = -2 + 12 * (f - 1) / 299.0
        x = 1.0 + 0.25 * math.sin(2 * math.pi * (f - 1) / 45.0)
        z = 1.2 + 0.2 * math.sin(2 * math.pi * (f - 1) / 30.0)
        key_obj_loc(kertas, (x, cy + 2.5, z), f)
        key_obj_rot(
            kertas,
            (90 + 20 * math.sin(2 * math.pi * (f - 1) / 30.0),
             0,
             360 * (f - 1) / 45.0),
            f,
        )
    # Menyelinap ke balik semak (frame 300-315), lalu diam di sana.
    key_obj_loc(kertas, (1.0, 12.5, 1.2), 300)
    key_obj_loc(kertas, (1.5, 12.3, 0.9), 308)
    key_obj_loc(kertas, (2.4, 11.5, 0.5), 315)
    key_obj_loc(kertas, (2.4, 11.5, 0.5), 330)
    key_obj_rot(kertas, (90 + 20 * math.sin(2 * math.pi * 299 / 30.0), 0, 360 * 299 / 45.0), 300)
    key_obj_rot(kertas, (90 + 20 * math.sin(2 * math.pi * 314 / 30.0), 0, 360 * 314 / 45.0), 315)
    set_linear(kertas, ["rotation_euler"])

    # ------------------------------------------------------------------
    # Dunia: langit senja jingga
    # ------------------------------------------------------------------
    world = bpy.data.worlds.new("SenjaJalan")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (1.0, 0.55, 0.25, 1.0)
    bg.inputs["Strength"].default_value = 0.7
    bpy.context.scene.world = world

    # ------------------------------------------------------------------
    # Pencahayaan: matahari senja + key/fill netral (baju tetap biru vivid)
    # Key & fill diparent ke armature supaya mengikuti karakter sepanjang lari.
    # ------------------------------------------------------------------
    bpy.ops.object.light_add(type="SUN", location=(-6, 4, 3))
    sun = bpy.context.active_object
    sun.name = "MatahariSenja"
    sun.data.energy = 1.6
    sun.data.color = (1.0, 0.7, 0.45)
    look_at(sun, (0, 0, 1.0))

    bpy.ops.object.light_add(type="AREA", location=(2.5, 3, 3))
    key = bpy.context.active_object
    key.name = "Key"
    key.data.energy = 60
    key.data.shape = "DISK"
    key.data.size = 3.0
    key.data.color = (1.0, 1.0, 1.0)
    look_at(key, (0, 0, 1.0))

    bpy.ops.object.light_add(type="AREA", location=(-2, 3, 2))
    fill = bpy.context.active_object
    fill.name = "Fill"
    fill.data.energy = 25
    fill.data.shape = "DISK"
    fill.data.size = 2.0
    fill.data.color = (0.92, 0.96, 1.0)
    look_at(fill, (0, 0, 1.0))

    bpy.ops.object.light_add(type="AREA", location=(0, -4, 3))
    rim = bpy.context.active_object
    rim.name = "Rim"
    rim.data.energy = 40
    rim.data.shape = "DISK"
    rim.data.size = 2.0
    look_at(rim, (0, 0, 1.2))

    # Key & fill mengikuti karakter (parent ke armature, posisi dipertahankan).
    for lamp in (key, fill):
        bpy.ops.object.select_all(action="DESELECT")
        lamp.select_set(True)
        arm_obj.select_set(True)
        bpy.context.view_layer.objects.active = arm_obj
        bpy.ops.object.parent_set(type="OBJECT", keep_transform=True)
    bpy.ops.object.select_all(action="DESELECT")

    # ------------------------------------------------------------------
    # Kamera tracking depan-samping (koreksi: x +1,5, y = karakter +5,8,
    # z 1,3 — jarak ~6 unit supaya karakter ~55% lebar frame, bukan ~85%).
    bpy.ops.object.camera_add(location=(1.5, 3.8, 1.3))
    cam = bpy.context.active_object
    cam.name = "KameraUtama"
    cam.data.lens = 35
    cam.data.sensor_fit = "VERTICAL"
    bpy.context.scene.camera = cam
    look_at(cam, (0, -2, 0.9))

    key_obj_loc(cam, (1.5, 3.8, 1.3), 1)
    key_obj_loc(cam, (1.5, 15.8, 1.3), 300)
    key_obj_loc(cam, (1.5, 15.8, 1.3), 330)
    set_linear(cam, ["location"])

    # ------------------------------------------------------------------
    # Animasi karakter: lari kecil +Y (y -2 -> +10), berhenti ~300
    # Sumbu tulang: ayun depan/belakang = rotasi X; ayun samping = rotasi Z.
    # ------------------------------------------------------------------
    arm_obj.location = (0, -2, 0)
    arm_obj.rotation_euler = (0, 0, 0)
    arm_obj.keyframe_insert(data_path="location", frame=1)
    arm_obj.location = (0, 10, 0)
    arm_obj.keyframe_insert(data_path="location", frame=300)
    arm_obj.keyframe_insert(data_path="location", frame=330)
    set_linear(arm_obj, ["location"])

    # Siklus lari 15 frame: sampel tiap 4 frame, interpolasi LINEAR.
    # Fase awal digeser -0,96 rad (~-55 derajat) supaya frame 1 sama dengan
    # pose akhir adegan 1 (matched cut transisi 1->2: thigh.L -30, thigh.R
    # +30, lengan berlawanan, punggung condong -8; arah +Y dan kamera depan
    # juga sama). Tanpa geseran, frame 1 kaki rapat (fase 0) — patah.
    PHASE0 = -0.96
    run_bones = ["thigh.L", "thigh.R", "shin.L", "shin.R",
                 "upper_arm.L", "upper_arm.R", "forearm.L", "forearm.R"]
    for f in range(1, 301, 4):
        ph = 2 * math.pi * (f - 1) / 15.0 + PHASE0
        s = math.sin(ph)
        pose_bone(arm_obj, "thigh.L", (35 * s, 0, 0), f)
        pose_bone(arm_obj, "thigh.R", (-35 * s, 0, 0), f)
        pose_bone(arm_obj, "shin.L", (-42.5 + 27.5 * s, 0, 0), f)
        pose_bone(arm_obj, "shin.R", (-42.5 - 27.5 * s, 0, 0), f)
        pose_bone(arm_obj, "upper_arm.L", (-25 * s, 0, 0), f)
        pose_bone(arm_obj, "upper_arm.R", (25 * s, 0, 0), f)
        pose_bone(arm_obj, "forearm.L", (50 - 10 * s, 0, 0), f)
        pose_bone(arm_obj, "forearm.R", (50 + 10 * s, 0, 0), f)
        # Pantulan lari (root naik-turun 2x per siklus, fase ikut PHASE0).
        pose_bone_loc(arm_obj, "root", (0, 0, 0.04 * abs(math.sin(math.pi * (f - 1) / 7.5 + PHASE0 / 2))), f)
    set_linear(arm_obj, run_bones + ["root"])

    # Tulang punggung condong ke depan saat lari, tegak saat berhenti.
    for f, ang in ((1, (-8, 0, 0)), (300, (-8, 0, 0)), (315, (0, 0, 0)), (330, (0, 0, 0))):
        pose_bone(arm_obj, "spine", ang, f)

    # Kepala menoleh kiri-kanan mencari kertas, lalu menengok ke taman (+X).
    for f in range(1, 301, 15):
        yaw = 15 * math.sin(2 * math.pi * (f - 1) / 60.0)
        pose_bone(arm_obj, "head", (-5, yaw, 0), f)
    pose_bone(arm_obj, "head", (-5, 0, 0), 300)
    pose_bone(arm_obj, "head", (0, 30, 0), 315)
    pose_bone(arm_obj, "head", (0, 30, 0), 330)

    # Berhenti mendadak: semua tulang lari kembali netral (frame 300-315).
    for bone in run_bones:
        pose_bone(arm_obj, bone, (0, 0, 0), 315)
        pose_bone(arm_obj, bone, (0, 0, 0), 330)
    pose_bone_loc(arm_obj, "root", (0, 0, 0), 315)
    pose_bone_loc(arm_obj, "root", (0, 0, 0), 330)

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
