# build_roblox_character.py
# Membangun karakter 3D BARU bergaya Roblox (kotak/blocky) v2 dari nol.
# Dijalankan headless:  blender -b --python build_roblox_character.py
# Hasil: roblox-character.blend (karakter + rig) di folder yang sama.
#
# v2 = perbaikan dari v1 (yang ditolak Afif: "kotak jelek amat, tidak
# seperti roblox") memakai proporsi R6 dari Gemini (2026-11-28), diskalakan
# supaya tinggi total tetap ~1,6 unit seperti v1 (kamera shot_01 tetap pas):
#   - Kepala kubus 0,37^3, LANGSUNG di atas torso (TANPA leher, tanpa celah).
#     Rasio kepala/torso = 0,37/0,62 = 0,60 (v1: 0,76).
#   - Lengan 0,31 lebar, pusat X +-0,477 -> celah nyata ~0,012 dari torso
#     (v1: lengan nempel rata, tidak kelihatan).
#   - Kaki 0,31 lebar, pusat X +-0,17 -> celah 0,03 di tengah
#     (v1: kaki hampir rapat, terbaca satu kotak).
#   - Mata BULAT (bola kecil), bukan persegi panjang vertikal.
#   - Rambut BERVOLUME (tutup atas + sisi + belakang + poni), bukan lempeng.
#   - Bevel kecil (0,01) di sudut balok utama supaya tepi menangkap cahaya.
#   - Rig 18 tulang seperti v1, rigid weights, pivot tepat di sendi.
# Karakter ini belum bernama: disebut "karakter Roblox/kotak" saja.
#
# v2b (2026-11-28): dekorasi pakaian atas permintaan Afif ("baju dan
# celananya lebih meriah, ada gambar, jangan polosan"): bintang kuning
# besar di dada, manset kuning di ujung lengan, strip kuning vertikal di
# sisi luar kaki, bintang kecil di paha kanan. Proporsi, wajah, rambut,
# dan rig TIDAK berubah.
#
# v2c (2026-11-28): Afif minta "warna yang cerah" — baju dan celana
# dibuat jauh lebih terang (biru langit vivid + biru royal). Kuning
# bintang/manset/strip, kulit, rambut, dan sepatu TIDAK berubah.
# Hanya warna yang berubah; proporsi, dekorasi, dan rig tetap.
#
# v2d (2026-11-28): Afif mengonfirmasi foto referensi ("Ini") — wajah
# disesuaikan dengan referensi: senyum busur (torus) DIHAPUS, diganti
# mulut GARIS LURUS datar; mata bulat diganti persegi kecil seperti
# referensi. Proporsi R6, rambut, warna cerah v2c, dekorasi kuning,
# dan rig TIDAK berubah.
#
# v2e (2026-11-28): Afif minta "samakan saja karakternya seperti yang
# saya kirim" — disamakan persis dengan karakter berbaju biru di foto
# referensi: SEMUA dekorasi kuning DIHAPUS (bintang dada, bintang paha,
# manset, strip), baju kembali biru medium polos (0.12, 0.35, 0.85),
# celana biru tua gelap (0.08, 0.14, 0.42), sepatu GELAP (bukan putih).
# Wajah (mulut garis lurus, mata kotak), rambut, proporsi, rig tetap v2d.
#
# v2f (2026-11-29): Afif bertanya "Kenapa warna nya jadi biru polos
# lagi ??" lalu memutuskan "Kembalikan bintang + warna cerah, wajah
# tetap seperti referensi" — tampilan kembali seperti v2d (= v2c +
# wajah referensi): dekorasi kuning + warna cerah dikembalikan,
# wajah (mulut garis lurus, mata kotak) TETAP seperti v2d/v2e.
#
# CATATAN SINKRON: salinan ini tinggal di andai-saja-lokal. Beda dengan
# file sumber di ~/workspace/blender/ hanya pada OUT_BLEND (relatif ke
# folder skrip, output roblox-character.blend) dan nama file di header.
# Desain karakter TIDAK diubah di sini.

import bpy
import math
import bmesh
import os
from mathutils import Vector

# .blend hasil build ditulis di folder yang sama dengan skrip ini,
# supaya proyek bisa jalan di mesin mana pun (lokal maupun GitHub Actions).
# Nama file HARUS roblox-character.blend — itulah yang dicari
# shots/shot_01/assembly.py.
OUT_BLEND = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "roblox-character.blend"
)

# ----------------------------------------------------------------------------
# Bersihkan scene
# ----------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)

# ----------------------------------------------------------------------------
# Material
# ----------------------------------------------------------------------------
def make_material(name, color, roughness=0.7):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        try:
            bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
        except Exception:
            bsdf.inputs[0].default_value = (color[0], color[1], color[2], 1.0)
        try:
            bsdf.inputs["Roughness"].default_value = roughness
        except Exception:
            pass
    return mat

SKIN = make_material("Kulit", (0.93, 0.72, 0.55), 0.65)
BLUE = make_material("BajuBiru", (0.15, 0.60, 1.0), 0.8)
DARKBLUE = make_material("CelanaBiruRoyal", (0.20, 0.40, 0.95), 0.8)
WHITE = make_material("SepatuPutih", (0.95, 0.95, 0.95), 0.5)
BLACK = make_material("Hitam", (0.07, 0.07, 0.07), 0.6)
YELLOW = make_material("KuningBintang", (0.98, 0.78, 0.08), 0.6)

# ----------------------------------------------------------------------------
# Helper geometri
# ----------------------------------------------------------------------------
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

def add_bevel(obj, width=0.01, segments=2):
    """Bevel kecil di semua sudut tajam, lalu di-apply (bukan modifier)."""
    try:
        bpy.context.view_layer.objects.active = obj
        mod = obj.modifiers.new(name="BevelKecil", type='BEVEL')
        mod.width = width
        mod.segments = segments
        mod.limit_method = 'ANGLE'
        bpy.ops.object.modifier_apply(modifier=mod.name)
    except Exception as e:
        print(f"  [peringatan] bevel gagal untuk {obj.name}: {e}")
        try:
            m = obj.modifiers.get("BevelKecil")
            if m is not None:
                obj.modifiers.remove(m)
        except Exception:
            pass

def add_star(name, center, outer_r, inner_r, thickness, material):
    """Bintang 5 ujung: poligon 2D di bidang XZ (satu ujung menghadap ke
    atas), di-extrude tipis ke +Y. `center` = titik tengah bintang,
    ketebalan menjulur ke +Y dari center."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    verts = []
    for i in range(10):
        ang = math.pi / 2 + i * math.pi / 5
        r = outer_r if i % 2 == 0 else inner_r
        verts.append(bm.verts.new((r * math.cos(ang), 0.0, r * math.sin(ang))))
    bm.faces.new(verts)
    ret = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
    for elem in ret["geom"]:
        if isinstance(elem, bmesh.types.BMVert):
            elem.co.y += thickness
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = center
    if material is not None:
        obj.data.materials.append(material)
    return obj

# ----------------------------------------------------------------------------
# Bagian tubuh (setiap bagian = 1 objek mesh terpisah)
# Karakter menghadap +Y. Satuan Blender ~ meter. Tinggi total ~1,6
# (rambut sampai ~1,67). Tanah di z=0.
# ----------------------------------------------------------------------------
parts = {}

# Torso (baju biru): 0,62 x 0,31 x 0,62, z 0,62 - 1,24
parts["Torso"] = add_box("Torso", (0, 0, 0.93), (0.62, 0.31, 0.62), BLUE)
add_bevel(parts["Torso"])

# Kepala (kulit): kubus 0,37^3, z 1,24 - 1,61, LANGSUNG di atas torso.
# Rambut/mata/senyum digabung ke objek ini (seperti v1).
head = add_box("Kepala", (0, 0, 1.425), (0.37, 0.37, 0.37), SKIN)
add_bevel(head)

# Rambut BERVOLUME (abu sangat gelap, bukan hitam murni): tutup atas yang
# membungkus kepala + sisi kiri/kanan + belakang + poni depan.
hair_top = add_box("RambutAtas", (0, 0, 1.615), (0.41, 0.41, 0.10), BLACK)
hair_back = add_box("RambutBelakang", (0, -0.19, 1.47), (0.41, 0.07, 0.30), BLACK)
hair_side_l = add_box("RambutKiri", (-0.20, 0, 1.47), (0.07, 0.41, 0.30), BLACK)
hair_side_r = add_box("RambutKanan", (0.20, 0, 1.47), (0.07, 0.41, 0.30), BLACK)
hair_front = add_box("RambutDepan", (0, 0.19, 1.53), (0.41, 0.07, 0.14), BLACK)
for h in (hair_top, hair_back, hair_side_l, hair_side_r, hair_front):
    add_bevel(h)

# Mata PERSEGI (v2d, sesuai referensi): kotak gelap kecil, sedikit lebih
# tinggi dari lebarnya, menonjol tipis dari wajah (offset 0,003).
# Permukaan depan kepala di y=+0,185; kotak tebal 0,01 berpusat di y=0,193.
def add_eye(name, x):
    eye = add_box(name, (x, 0.193, 1.44), (0.045, 0.01, 0.065), BLACK)
    add_bevel(eye, width=0.003, segments=1)
    return eye

eye_l = add_eye("MataKiri", -0.085)
eye_r = add_eye("MataKanan", 0.085)

# Mulut GARIS LURUS (v2d, sesuai referensi): kotak tipis horizontal
# warna gelap, di tengah wajah depan (z 1,36, posisi senyum lama).
# Lebar 0,10, tinggi 0,015, tebal 0,01, offset 0,003 dari permukaan kepala.
mulut = add_box("Mulut", (0, 0.193, 1.36), (0.10, 0.01, 0.015), BLACK)
add_bevel(mulut, width=0.003, segments=1)

# Gabung kepala + rambut + wajah menjadi satu objek "Kepala".
bpy.ops.object.select_all(action='DESELECT')
for o in (head, hair_top, hair_back, hair_side_l, hair_side_r,
          hair_front, eye_l, eye_r, mulut):
    o.select_set(True)
bpy.context.view_layer.objects.active = head
bpy.ops.object.join()
head.name = "Kepala"
parts["Kepala"] = head

# Lengan (kanan = +X, kiri = -X). Pusat X +-0,477 -> tepi dalam lengan
# atas (0,477 - 0,155 = 0,322) terpisah ~0,012 dari sisi torso (0,31):
# ada celah nyata, bukan nempel. Kotak sengaja dibuat LEBIH PANJANG dari
# ruas tulangnya (overlap di tiap sendi) agar tidak ada celah saat ditekuk.
# Lengan atas z 0,86-1,24, lengan bawah z 0,60-0,92, tangan z 0,44-0,62.
for side, sx in (("Kanan", 1), ("Kiri", -1)):
    x = 0.477 * sx
    parts[f"LenganAtas{side}"] = add_box(
        f"LenganAtas{side}", (x, 0, 1.05), (0.31, 0.31, 0.38), BLUE)
    add_bevel(parts[f"LenganAtas{side}"])
    parts[f"LenganBawah{side}"] = add_box(
        f"LenganBawah{side}", (x, 0, 0.76), (0.28, 0.28, 0.32), BLUE)
    add_bevel(parts[f"LenganBawah{side}"])
    parts[f"Tangan{side}"] = add_box(
        f"Tangan{side}", (x, 0, 0.53), (0.26, 0.26, 0.18), SKIN)
    add_bevel(parts[f"Tangan{side}"])
    # Penutup bahu: kotak kecil di sudut atas torso, menempel ke spine
    # (diam). Saat lengan terangkat ia menutupi celah antara torso dan
    # ujung dalam lengan (pola yang sama seperti v1).
    parts[f"Bahu{side}"] = add_box(
        f"Bahu{side}", (0.36 * sx, 0, 1.18), (0.26, 0.31, 0.12), BLUE)

# Kaki. Satu kaki utuh 0,31 x 0,31 x 0,62 (z 0-0,62), pusat X +-0,17 ->
# celah 0,03 di tengah; dibagi jadi Paha + Betis dengan overlap di lutut
# supaya lutut bisa ditekuk tanpa celah (siluet luar tetap sama).
# Paha z 0,28-0,62, betis z 0,06-0,34, sepatu PUTIH z 0,00-0,10
# (v2f: kembali putih seperti v2/v2b/v2c/v2d — v2e sempat gelap).
for side, sx in (("Kanan", 1), ("Kiri", -1)):
    x = 0.17 * sx
    parts[f"Paha{side}"] = add_box(
        f"Paha{side}", (x, 0, 0.45), (0.31, 0.31, 0.34), DARKBLUE)
    add_bevel(parts[f"Paha{side}"])
    parts[f"Betis{side}"] = add_box(
        f"Betis{side}", (x, 0, 0.20), (0.31, 0.31, 0.28), DARKBLUE)
    add_bevel(parts[f"Betis{side}"])
    parts[f"Sepatu{side}"] = add_box(
        f"Sepatu{side}", (x, 0.02, 0.05), (0.33, 0.36, 0.10), WHITE)
    add_bevel(parts[f"Sepatu{side}"])

# ----------------------------------------------------------------------------
# DEKORASI PAKAIAN v2b, dikembalikan di v2f (Afif: "Kembalikan bintang +
# warna cerah, wajah tetap seperti referensi"). Kuning keemasan, kontras
# dengan biru. Dekorasi ikut tulang yang sama dengan bagian yang
# ditempelinya (rigid weights, lihat PRIMARY_BONE di bawah).
# ----------------------------------------------------------------------------
# Bintang BESAR di dada depan: lebar 0,32 (setengah lebar torso), tengah
# dada (z 0,93). Permukaan depan torso di y=+0,155; bintang menempel
# dari y=0,158 sampai 0,168 (tebal 0,01).
parts["BintangDada"] = add_star(
    "BintangDada", (0, 0.158, 0.93), 0.16, 0.065, 0.01, YELLOW)
add_bevel(parts["BintangDada"], width=0.004, segments=1)

# Manset kuning di ujung bawah kedua lengan bawah (pita melingkari lengan).
for side, sx in (("Kanan", 1), ("Kiri", -1)):
    parts[f"Manset{side}"] = add_box(
        f"Manset{side}", (0.477 * sx, 0, 0.67), (0.30, 0.30, 0.08), YELLOW)
    add_bevel(parts[f"Manset{side}"])

# Strip vertikal kuning di sisi LUAR tiap kaki: dua potong (paha + betis)
# supaya masing-masing ikut tulang yang benar. Tebal 0,012 di X, lebar
# 0,08 di Y, menempel rata di permukaan luar kaki (x = +-0,325).
for side, sx in (("Kanan", 1), ("Kiri", -1)):
    parts[f"StripPaha{side}"] = add_box(
        f"StripPaha{side}", (0.334 * sx, 0, 0.46), (0.012, 0.08, 0.28), YELLOW)
    parts[f"StripBetis{side}"] = add_box(
        f"StripBetis{side}", (0.334 * sx, 0, 0.21), (0.012, 0.08, 0.22), YELLOW)

# Bintang KECIL di paha kanan depan (aksen): lebar 0,10, di permukaan
# depan paha kanan (y=+0,155), tengah paha (z 0,45).
parts["BintangPahaKanan"] = add_star(
    "BintangPahaKanan", (0.17, 0.158, 0.45), 0.05, 0.02, 0.008, YELLOW)

print(f"[build] {len(parts)} objek bagian tubuh dibuat")

# ----------------------------------------------------------------------------
# Armature / rig (18 tulang, pivot TEPAT di sendi)
# ----------------------------------------------------------------------------
arm_data = bpy.data.armatures.new("RigKotak")
arm_obj = bpy.data.objects.new("RigKotak", arm_data)
bpy.context.collection.objects.link(arm_obj)
bpy.context.view_layer.objects.active = arm_obj
bpy.ops.object.mode_set(mode='EDIT')

def add_bone(name, head_xyz, tail_xyz, parent=None):
    b = arm_data.edit_bones.new(name)
    b.head = head_xyz
    b.tail = tail_xyz
    if parent is not None:
        b.parent = parent
    return b

root = add_bone("root", (0, 0, 0), (0, 0, 0.06))
spine = add_bone("spine", (0, 0, 0.62), (0, 0, 1.24), root)
# Tulang neck tetap ada (untuk hitungan 18 tulang seperti v1) tapi TIDAK
# ada mesh leher: kepala langsung di atas torso.
neck = add_bone("neck", (0, 0, 1.18), (0, 0, 1.24), spine)
head_b = add_bone("head", (0, 0, 1.24), (0, 0, 1.61), neck)

bones = {}
for suffix, sx in ((".R", 1), (".L", -1)):
    sh = add_bone(f"shoulder{suffix}", (0, 0, 1.18), (0.477 * sx, 0, 1.18), spine)
    ua = add_bone(f"upper_arm{suffix}", (0.477 * sx, 0, 1.24), (0.477 * sx, 0, 0.86), sh)
    fa = add_bone(f"forearm{suffix}", (0.477 * sx, 0, 0.86), (0.477 * sx, 0, 0.60), ua)
    ha = add_bone(f"hand{suffix}", (0.477 * sx, 0, 0.60), (0.477 * sx, 0, 0.44), fa)
    th = add_bone(f"thigh{suffix}", (0.17 * sx, 0, 0.62), (0.17 * sx, 0, 0.31), root)
    sn = add_bone(f"shin{suffix}", (0.17 * sx, 0, 0.31), (0.17 * sx, 0, 0.10), th)
    ft = add_bone(f"foot{suffix}", (0.17 * sx, 0, 0.10), (0.17 * sx, 0.16, 0.10), sn)
    bones[suffix] = (sh, ua, fa, ha, th, sn, ft)

bpy.ops.object.mode_set(mode='OBJECT')
print(f"[build] armature dibuat: {len(arm_data.bones)} tulang")

# ----------------------------------------------------------------------------
# Parenting dengan Automatic Weights (fallback: Envelope Weights)
# ----------------------------------------------------------------------------
def parent_auto(mesh_obj):
    bpy.ops.object.select_all(action='DESELECT')
    mesh_obj.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    try:
        res = bpy.ops.object.parent_set(type='ARMATURE_AUTO')
        if res != {'FINISHED'}:
            raise RuntimeError(f"parent_set mengembalikan {res}")
        return "AUTO"
    except Exception as e:
        print(f"  [peringatan] AUTO gagal untuk {mesh_obj.name}: {e}")
        mesh_obj.parent = None
        bpy.ops.object.select_all(action='DESELECT')
        mesh_obj.select_set(True)
        arm_obj.select_set(True)
        bpy.context.view_layer.objects.active = arm_obj
        bpy.ops.object.parent_set(type='ARMATURE_ENVELOPE')
        return "ENVELOPE"

for name, obj in parts.items():
    method = parent_auto(obj)
    n_groups = len(obj.vertex_groups)
    print(f"[build] {name}: parenting {method}, {n_groups} vertex group")

# KOREKSI (sama seperti v1): Automatic Weights menyebar bobot ke
# tulang-tulang tetangga sehingga kotak kaku ikut deformasi. Karakter
# kotak harus kaku per bagian: tiap bagian 100% mengikuti SATU tulang.
PRIMARY_BONE = {
    "Torso": "spine", "Kepala": "head",
    "LenganAtasKanan": "upper_arm.R", "LenganBawahKanan": "forearm.R",
    "TanganKanan": "hand.R", "BahuKanan": "spine",
    "LenganAtasKiri": "upper_arm.L", "LenganBawahKiri": "forearm.L",
    "TanganKiri": "hand.L", "BahuKiri": "spine",
    "PahaKanan": "thigh.R", "BetisKanan": "shin.R", "SepatuKanan": "foot.R",
    "PahaKiri": "thigh.L", "BetisKiri": "shin.L", "SepatuKiri": "foot.L",
    "BintangDada": "spine",
    "MansetKanan": "forearm.R", "MansetKiri": "forearm.L",
    "StripPahaKanan": "thigh.R", "StripBetisKanan": "shin.R",
    "StripPahaKiri": "thigh.L", "StripBetisKiri": "shin.L",
    "BintangPahaKanan": "thigh.R",
}

def rigid_weights(obj, bone_name):
    for vg in list(obj.vertex_groups):
        if vg.name != bone_name:
            obj.vertex_groups.remove(vg)
    vg = obj.vertex_groups.get(bone_name)
    if vg is None:
        vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')

for name, obj in parts.items():
    rigid_weights(obj, PRIMARY_BONE[name])
    print(f"[build] {name}: rigid -> {PRIMARY_BONE[name]}")

# ----------------------------------------------------------------------------
# Validasi ringan + simpan
# ----------------------------------------------------------------------------
bpy.ops.object.select_all(action='DESELECT')
problems = []
for name, obj in parts.items():
    mods = [m for m in obj.modifiers if m.type == 'ARMATURE']
    if not mods:
        problems.append(f"{name}: tidak ada Armature modifier")
    if len(obj.vertex_groups) == 0:
        problems.append(f"{name}: tidak ada vertex group")
if problems:
    print("[build] MASALAH:")
    for p in problems:
        print("  - " + p)
else:
    print("[build] semua bagian punya Armature modifier + vertex group")

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print(f"[build] SELESAI, tersimpan: {OUT_BLEND}")
