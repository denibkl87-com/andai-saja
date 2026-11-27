# build_roblox_character.py
# Membangun karakter 3D BARU bergaya Roblox (kotak/blocky) dari nol.
# Dijalankan headless:  blender -b --python build_roblox_character.py
# Hasil: roblox-character.blend (karakter + rig) di folder yang sama.
#
# Desain (tidak memakai desain karakter lama):
#   - Proporsi klasik Roblox: kepala kubus, torso kotak, lengan & kaki balok.
#   - Tinggi total ~1.6 unit. Rambut hitam kotak (mangkuk kotak).
#   - Wajah sederhana: dua mata titik hitam + senyum kecil (geometri tipis).
#   - Baju biru, celana biru gelap, sepatu putih.
#   - Rig: root, spine, neck, head, shoulder/upper_arm/forearm/hand L/R,
#     thigh/shin/foot L/R. Parenting dengan Automatic Weights (fallback Envelope).
#   - Karakter ini belum bernama: disebut "karakter Roblox/kotak" saja.

import bpy
import math
import os
from mathutils import Vector

# .blend hasil build ditulis di folder yang sama dengan skrip ini,
# supaya proyek bisa jalan di mesin mana pun (lokal maupun GitHub Actions).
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
BLUE = make_material("BajuBiru", (0.12, 0.35, 0.85), 0.8)
DARKBLUE = make_material("CelanaBiruGelap", (0.08, 0.14, 0.42), 0.8)
WHITE = make_material("SepatuPutih", (0.95, 0.95, 0.95), 0.5)
BLACK = make_material("Hitam", (0.07, 0.07, 0.07), 0.6)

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

# ----------------------------------------------------------------------------
# Bagian tubuh (setiap bagian = 1 objek mesh terpisah)
# Karakter menghadap +Y. Satuan Blender ~ meter. Tinggi total ~1.6.
# ----------------------------------------------------------------------------
parts = {}

# Torso (baju biru): z 0.55 - 1.05
parts["Torso"] = add_box("Torso", (0, 0, 0.80), (0.55, 0.28, 0.50), BLUE)
# Leher (kulit): z 1.02 - 1.13
parts["Leher"] = add_box("Leher", (0, 0, 1.075), (0.16, 0.16, 0.11), SKIN)

# Kepala (kulit): kubus z 1.10 - 1.52, lalu rambut/mata/senyum digabung ke objek ini.
head = add_box("Kepala", (0, 0, 1.31), (0.42, 0.40, 0.42), SKIN)
hair_top = add_box("RambutAtas", (0, 0, 1.545), (0.46, 0.44, 0.09), BLACK)
hair_front = add_box("RambutDepan", (0, 0.19, 1.475), (0.46, 0.07, 0.15), BLACK)
hair_back = add_box("RambutBelakang", (0, -0.19, 1.42), (0.46, 0.07, 0.28), BLACK)
hair_side_l = add_box("RambutKiri", (-0.20, 0, 1.42), (0.07, 0.38, 0.28), BLACK)
hair_side_r = add_box("RambutKanan", (0.20, 0, 1.42), (0.07, 0.38, 0.28), BLACK)
eye_l = add_box("MataKiri", (-0.09, 0.205, 1.34), (0.06, 0.02, 0.09), BLACK)
eye_r = add_box("MataKanan", (0.09, 0.205, 1.34), (0.06, 0.02, 0.09), BLACK)
# Senyum: torus penuh, rotasi di-bake ke mesh DULU, baru hapus setengah
# atasnya (z mesh > 0) -> tinggal busur bawah = senyum.
# (Operator torus di Blender 5.2 tidak punya parameter "arc".)
bpy.ops.mesh.primitive_torus_add(
    major_radius=0.07, minor_radius=0.012,
    major_segments=24, minor_segments=8,
    location=(0, 0.205, 1.25), rotation=(-math.pi / 2, 0, 0),
)
smile = bpy.context.active_object
smile.name = "Senyum"
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
import bmesh
_me = smile.data
_bm = bmesh.new()
_bm.from_mesh(_me)
_hapus = [v for v in _bm.verts if v.co.z > 0.001]
bmesh.ops.delete(_bm, geom=_hapus, context='VERTS')
_bm.to_mesh(_me)
_bm.free()
_me.update()
smile.data.materials.append(BLACK)

# Gabung kepala + rambut + wajah menjadi satu objek "Kepala".
bpy.ops.object.select_all(action='DESELECT')
for o in (head, hair_top, hair_front, hair_back, hair_side_l, hair_side_r,
          eye_l, eye_r, smile):
    o.select_set(True)
bpy.context.view_layer.objects.active = head
bpy.ops.object.join()
head.name = "Kepala"
parts["Kepala"] = head

# Lengan (kanan = +X, kiri = -X). Kotak-kotak sengaja dibuat LEBIH PANJANG
# dari ruas tulangnya (overlap ~0.06 di tiap sendi) agar tidak ada celah
# saat sendi ditekuk — ujung kotak harus menembus ke dalam sendi.
# Lengan atas z 0.72-1.05 (rata dengan puncak torso, tanpa tonjolan bahu),
# lengan bawah z 0.52-0.84, tangan z 0.44-0.62.
for side, sx in (("Kanan", 1), ("Kiri", -1)):
    x = 0.365 * sx
    parts[f"LenganAtas{side}"] = add_box(
        f"LenganAtas{side}", (x, 0, 0.885), (0.20, 0.18, 0.33), BLUE)
    parts[f"LenganBawah{side}"] = add_box(
        f"LenganBawah{side}", (x, 0, 0.68), (0.18, 0.18, 0.32), BLUE)
    parts[f"Tangan{side}"] = add_box(
        f"Tangan{side}", (x, 0, 0.53), (0.16, 0.16, 0.18), SKIN)
    # Penutup bahu: kotak kecil di sudut bahu, menempel ke spine (diam).
    # Di pose istirahat ia tersembunyi di dalam torso+lengan; saat lengan
    # terangkat ia menutupi celah antara torso dan ujung dalam lengan.
    parts[f"Bahu{side}"] = add_box(
        f"Bahu{side}", (0.30 * sx, 0, 0.99), (0.22, 0.18, 0.12), BLUE)

# Kaki. Paha z 0.24-0.60, betis z 0.06-0.36, sepatu putih z 0.00-0.12.
for side, sx in (("Kanan", 1), ("Kiri", -1)):
    x = 0.14 * sx
    parts[f"Paha{side}"] = add_box(
        f"Paha{side}", (x, 0, 0.42), (0.22, 0.22, 0.36), DARKBLUE)
    parts[f"Betis{side}"] = add_box(
        f"Betis{side}", (x, 0, 0.21), (0.22, 0.22, 0.30), DARKBLUE)
    parts[f"Sepatu{side}"] = add_box(
        f"Sepatu{side}", (x, 0.04, 0.06), (0.24, 0.32, 0.12), WHITE)

print(f"[build] {len(parts)} objek bagian tubuh dibuat")

# ----------------------------------------------------------------------------
# Armature / rig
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
spine = add_bone("spine", (0, 0, 0.55), (0, 0, 1.02), root)
neck = add_bone("neck", (0, 0, 1.02), (0, 0, 1.12), spine)
head_b = add_bone("head", (0, 0, 1.12), (0, 0, 1.50), neck)

bones = {}
for suffix, sx in ((".R", 1), (".L", -1)):
    sh = add_bone(f"shoulder{suffix}", (0, 0, 1.00), (0.30 * sx, 0, 1.00), spine)
    ua = add_bone(f"upper_arm{suffix}", (0.36 * sx, 0, 1.00), (0.36 * sx, 0, 0.78), sh)
    fa = add_bone(f"forearm{suffix}", (0.36 * sx, 0, 0.78), (0.36 * sx, 0, 0.58), ua)
    ha = add_bone(f"hand{suffix}", (0.36 * sx, 0, 0.58), (0.36 * sx, 0, 0.46), fa)
    th = add_bone(f"thigh{suffix}", (0.14 * sx, 0, 0.55), (0.14 * sx, 0, 0.30), root)
    sn = add_bone(f"shin{suffix}", (0.14 * sx, 0, 0.30), (0.14 * sx, 0, 0.10), th)
    ft = add_bone(f"foot{suffix}", (0.14 * sx, 0, 0.10), (0.14 * sx, 0.14, 0.10), sn)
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

# KOREKSI: Automatic Weights menyebar bobot ke tulang-tulang tetangga,
# sehingga kotak-kotak kaku ikut tertarik/deformasi saat satu tulang diputar
# (terlihat di pose tes: lengan melengkung, torso ikut miring).
# Karakter kotak harus kaku per bagian: tiap bagian 100% mengikuti SATU
# tulang utamanya. Ini tetap berangkat dari Automatic Weights, lalu
# dibersihkan menjadi rigid.
PRIMARY_BONE = {
    "Torso": "spine", "Leher": "neck", "Kepala": "head",
    "LenganAtasKanan": "upper_arm.R", "LenganBawahKanan": "forearm.R",
    "TanganKanan": "hand.R", "BahuKanan": "spine",
    "LenganAtasKiri": "upper_arm.L", "LenganBawahKiri": "forearm.L",
    "TanganKiri": "hand.L", "BahuKiri": "spine",
    "PahaKanan": "thigh.R", "BetisKanan": "shin.R", "SepatuKanan": "foot.R",
    "PahaKiri": "thigh.L", "BetisKiri": "shin.L", "SepatuKiri": "foot.L",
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
