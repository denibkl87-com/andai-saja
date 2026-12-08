# build_cat.py
# Kucing matcha felt — karakter stop-motion BARU, dibangun dari nol via skrip.
# Dijalankan headless:  blender -b --python build_cat.py
# Hasil: kucing-matcha-cat.blend (karakter + rig) di folder yang sama.
# Bisa juga di-import: build_cat() mengembalikan dict objek.
#
# Desain (dari video referensi Afif, 26,8 dtk):
#   - Kucing felt oranye (#D98A3D), badan/kepala/telinga/ekor membulat.
#   - Mata bead hitam mengkilap + highlight putih kecil.
#   - Kumis tipis, hidung segitiga pink, mulut garis "w" tipis.
#   - Celemek hijau tua (#2F5D3A) + tali bahu + saku.
#   - Tampilan felt = Principled BSDF sheen tinggi + noise bump.
#     JANGAN hair particle (terlalu lambat untuk render).
#   - Rig sederhana: armature 6 tulang (Root, Spine, Head, Arm.L, Arm.R,
#     Tail); tiap mesh di-parent ke SATU tulang (bone parenting, tanpa
#     vertex weight) supaya pose stepped mudah di-keyframe.
# Karakter ini JANGAN dinamai — disebut "kucing matcha" saja (Afif yang
# memberi nama nanti).

import bpy
import math
import os
from mathutils import Vector, Matrix

BASE = os.path.dirname(os.path.abspath(__file__))
OUT_BLEND = os.path.join(BASE, "kucing-matcha-cat.blend")

# Posisi dasar kucing (berdiri di lantai, di belakang meja, menghadap +Y
# = menghadap kamera). Sumbu: +X = kiri gambar, -X = kanan gambar.
CAT_Y = -0.40


# ----------------------------------------------------------------------------
# Util
# ----------------------------------------------------------------------------
def srgb_to_linear(hexcolor):
    """'#D98A3D' -> tuple linear (r, g, b) untuk input warna Blender."""
    h = hexcolor.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    out = []
    for c in vals:
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def set_input(node, name, value):
    try:
        node.inputs[name].default_value = value
    except Exception:
        pass


def felt_material(name, hexcolor, roughness=1.0, sheen=1.0,
                  highlight=None, mix_strength=0.30):
    """Material felt v4: variasi warna mottled + bump kasar + bump mikro.
    (Serat rambut beneran SUDAH DICOBA 2026-12-07: 46k strand -> 337 dtk/
    frame close-up = 2,5x baseline DAN hasilnya tumpukan jerami yang
    menelan wajah. Hair DITOLAK — wol dibuat lewat fuzz shell + material.)
    Highlight WAJIB sekeluarga warna dasar: versi lama mencampur semua
    material ke oranye terang sehingga celemek hijau terbaca cokelat pucat."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    base = srgb_to_linear(hexcolor)
    light = srgb_to_linear(highlight or hexcolor)
    nvar = mat.node_tree.nodes.new("ShaderNodeTexNoise")
    nvar.inputs["Scale"].default_value = 15.0
    nvar.inputs["Detail"].default_value = 3.0
    nvar.inputs["Roughness"].default_value = 0.8
    mix = mat.node_tree.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = 'MIX'
    mix.inputs[1].default_value = (*base, 1.0)
    mix.inputs[2].default_value = (*light, 1.0)
    mix_scale = mat.node_tree.nodes.new("ShaderNodeMath")
    mix_scale.operation = 'MULTIPLY'
    mix_scale.inputs[1].default_value = mix_strength
    mat.node_tree.links.new(nvar.outputs["Fac"], mix_scale.inputs[0])
    mat.node_tree.links.new(mix_scale.outputs["Value"], mix.inputs["Fac"])
    mat.node_tree.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Sheen weight", sheen)
    set_input(bsdf, "Sheen roughness", 0.4)
    set_input(bsdf, "Sheen tint", 0.5)
    nt = mat.node_tree.nodes.new("ShaderNodeTexNoise")
    nt.inputs["Scale"].default_value = 70.0
    nt.inputs["Detail"].default_value = 3.0
    nt.inputs["Roughness"].default_value = 0.8
    nt2 = mat.node_tree.nodes.new("ShaderNodeTexNoise")
    nt2.inputs["Scale"].default_value = 300.0
    nt2.inputs["Detail"].default_value = 2.0
    nt2.inputs["Roughness"].default_value = 0.9
    bump = mat.node_tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.015
    bump2 = mat.node_tree.nodes.new("ShaderNodeBump")
    bump2.inputs["Strength"].default_value = 0.25
    bump2.inputs["Distance"].default_value = 0.004
    mat.node_tree.links.new(nt.outputs["Fac"], bump.inputs["Height"])
    mat.node_tree.links.new(bump.outputs["Normal"], bump2.inputs["Normal"])
    mat.node_tree.links.new(nt2.outputs["Fac"], bump2.inputs["Height"])
    mat.node_tree.links.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def fuzz_material(name, hexcolor):
    """Material cangkang fuzz: semi-transparan, alpha dipecah noise supaya
    tepi siluet berbulu (bukan garis keras). Dipakai cangkang Solidify."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*srgb_to_linear(hexcolor), 1.0)
    set_input(bsdf, "Roughness", 1.0)
    set_input(bsdf, "Sheen weight", 1.0)
    set_input(bsdf, "Sheen roughness", 0.35)
    set_input(bsdf, "Sheen tint", 0.5)
    nt = mat.node_tree.nodes.new("ShaderNodeTexNoise")
    nt.inputs["Scale"].default_value = 80.0
    nt.inputs["Detail"].default_value = 2.0
    nt.inputs["Roughness"].default_value = 0.9
    mult = mat.node_tree.nodes.new("ShaderNodeMath")
    mult.operation = 'MULTIPLY'
    mult.inputs[1].default_value = 0.72
    mat.node_tree.links.new(nt.outputs["Fac"], mult.inputs[0])
    mat.node_tree.links.new(mult.outputs["Value"], bsdf.inputs["Alpha"])
    # Emisi lembut: serat di tepi siluet menghadap jauh dari lampu sehingga
    # diffuse ~0 (gelap) — emisi membuat halo tetap terbaca sebagai serat
    # yang kena cahaya, seperti di contoh.
    set_input(bsdf, "Emission Color", (*srgb_to_linear("#E79A4B"), 1.0))
    set_input(bsdf, "Emission Strength", 0.24)
    try:
        mat.blend_method = 'BLEND'
    except Exception:
        pass
    try:
        mat.shadow_method = 'NONE'
    except Exception:
        pass
    return mat


def fuzz_shell(obj, grow, mat):
    """Cangkang fuzz: DUPLIKAT mesh diperbesar (grow, mis. 1.06) + material
    fuzz. DIPAKAI sebagai pengganti Solidify — Solidify di Blender 5.2
    menghasilkan muka cangkang dengan normal TERBALIK (dot radial -1.00,
    terverifikasi 2026-12-07) sehingga cangkangnya tidak pernah ter-render
    meski geometrinya ada. Duplikat mesh punya normal luar yang benar.
    Mengembalikan objek cangkang (harus di-parent ke tulang yang sama
    dengan objek sumber)."""
    shell = obj.copy()
    shell.data = obj.data.copy()
    shell.scale = (grow, grow, grow)
    shell.data.materials.clear()
    shell.data.materials.append(mat)
    bpy.context.collection.objects.link(shell)
    return shell


def plain_material(name, hexcolor, roughness=0.8, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*srgb_to_linear(hexcolor), 1.0)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Metallic", metallic)
    return mat


def ball(name, loc, scale, mat, seg=32, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=seg, ring_count=rings, radius=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for p in o.data.polygons:
        p.use_smooth = True
    if mat is not None:
        o.data.materials.append(mat)
    return o


def box(name, loc, size, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = o.modifiers.new("Bevel", 'BEVEL')
        mod.width = bevel
        mod.segments = 2
    if mat is not None:
        o.data.materials.append(mat)
    return o


def cone(name, loc, r1, r2, depth, mat, vertices=24, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(
        vertices=vertices, radius1=r1, radius2=r2, depth=depth, location=loc,
        rotation=rot)
    o = bpy.context.active_object
    o.name = name
    for p in o.data.polygons:
        p.use_smooth = True
    if mat is not None:
        o.data.materials.append(mat)
    return o


def cyl(name, loc, radius, depth, mat, vertices=24, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=depth, location=loc,
        rotation=rot)
    o = bpy.context.active_object
    o.name = name
    for p in o.data.polygons:
        p.use_smooth = True
    if mat is not None:
        o.data.materials.append(mat)
    return o


def curve_arc(name, points, bevel, mat, loc=(0, 0, 0)):
    """Kurva Bezier 3D dari daftar titik (x, y, z) lokal + bevel bulat."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = bevel
    cu.bevel_resolution = 2
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(points) - 1)
    for bp, pt in zip(sp.bezier_points, points):
        bp.co = pt
        bp.handle_left_type = 'AUTO'
        bp.handle_right_type = 'AUTO'
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    if mat is not None:
        cu.materials.append(mat)
    return ob


# ----------------------------------------------------------------------------
# Bangun kucing
# ----------------------------------------------------------------------------
def build_cat():
    felt = felt_material("FeltOranye", "#A94E12", highlight="#D67F32",
                         mix_strength=0.34)
    cream = felt_material("FeltKrem", "#EFD9B4", highlight="#FFF0D2",
                          mix_strength=0.22)
    inner_ear = felt_material("FeltTelingaDalam", "#D98C63",
                              highlight="#EFB08A", mix_strength=0.25)
    apron = felt_material("CelemekHijau", "#174F32", roughness=0.95,
                          highlight="#2E6B45", mix_strength=0.28)
    apron_light = felt_material("CelemekHijauMuda", "#4E7D55",
                                roughness=0.95, highlight="#79A87B",
                                mix_strength=0.25)
    eye_mat = plain_material("MataBead", "#14100C", roughness=0.12)
    hi_mat = plain_material("HighlightMata", "#FFFFFF", roughness=0.1)
    nose_mat = plain_material("HidungPink", "#C97B7B", roughness=0.6)
    dark_mat = plain_material("GarisGelap", "#3A2415", roughness=0.7)
    whisker_mat = plain_material("Kumis", "#E8DCC8", roughness=0.5)
    # v4: material cangkang fuzz (oranye lebih terang — serat yang kena
    # cahaya di contoh memang lebih terang dari badan).
    fuzz = fuzz_material("BuluShell", "#B9631E")

    y = CAT_Y
    parts = {}

    # --- Badan ---------------------------------------------------------------
    # v3: kucing BERDIRI di lantai (bukan duduk di bangku). Badan lebih
    # panjang/ramping, kepala ~1/4 tinggi total (target: kepala ~1/3).
    parts["body"] = ball("Badan", (0, y, 0.48), (0.17, 0.14, 0.26), felt)
    # Kaki terlihat (berdiri di lantai di belakang meja)
    for sgn, nm in ((-1, "L"), (1, "R")):
        leg = cyl("Kaki" + nm, (sgn * 0.085, y, 0.15), 0.055, 0.18, felt,
                  vertices=16)
        parts["leg_" + nm] = leg
    parts["foot_l"] = ball("KakiKiri", (-0.09, y, 0.06),
                           (0.07, 0.09, 0.045), felt)
    parts["foot_r"] = ball("KakiKanan", (0.09, y, 0.06),
                           (0.07, 0.09, 0.045), felt)

    # --- Kepala --------------------------------------------------------------
    # v3: kepala LEBIH KECIL (diameter ~0.30 vs total ~1.10) supaya badan +
    # celemek terlihat, sesuai target (kepala ~1/3 tinggi total).
    parts["head"] = ball("Kepala", (0, y, 0.90), (0.15, 0.135, 0.14), felt)
    parts["muzzle"] = ball("Moncong", (0, y + 0.112, 0.858),
                           (0.052, 0.028, 0.034), cream)
    # Telinga segitiga kecil proporsional
    for sgn, nm in ((-1, "L"), (1, "R")):
        ex = sgn * 0.085
        ear = cone("Telinga" + nm, (ex, y, 1.02), 0.052, 0.0, 0.11, felt,
                   vertices=16, rot=(0, -sgn * 0.15, 0))
        parts["ear_" + nm] = ear
        inner = cone("TelingaDalam" + nm, (ex, y + 0.01, 1.018),
                     0.03, 0.0, 0.07, inner_ear, vertices=12,
                     rot=(0, -sgn * 0.15, 0))
        parts["ear_in_" + nm] = inner
    # Mata bead hitam + highlight
    eye_open = []
    for sgn, nm in ((-1, "L"), (1, "R")):
        ex = sgn * 0.055
        e = ball("Mata" + nm, (ex, y + 0.125, 0.93),
                 (0.022, 0.022, 0.022), eye_mat, seg=24, rings=12)
        eye_open.append(e)
        hi = ball("Highlight" + nm, (ex - sgn * 0.008, y + 0.14, 0.938),
                  (0.006, 0.006, 0.006), hi_mat, seg=12, rings=8)
        eye_open.append(hi)
    parts["eyes_open"] = eye_open
    # Mata terpejam (busur ∩, disembunyikan; dipakai adegan 7)
    eye_closed = []
    for sgn, nm in ((-1, "L"), (1, "R")):
        ex = sgn * 0.055
        arc = curve_arc(
            "MataTutup" + nm,
            [(-0.024, 0, 0.0), (0, 0, 0.016), (0.024, 0, 0.0)],
            0.004, dark_mat, loc=(ex, y + 0.128, 0.93))
        arc.hide_render = True
        eye_closed.append(arc)
    parts["eyes_closed"] = eye_closed
    # Hidung segitiga pink di permukaan moncong
    parts["nose"] = cone("Hidung", (0, y + 0.17, 0.885), 0.020, 0.0, 0.025,
                         nose_mat, vertices=3, rot=(math.pi, 0, 0))
    # Mulut garis "w" tipis di bawah hidung
    parts["mouth"] = curve_arc(
        "Mulut",
        [(-0.026, 0, 0.0), (-0.013, 0, -0.009), (0, 0, 0.0),
         (0.013, 0, -0.009), (0.026, 0, 0.0)],
        0.003, dark_mat, loc=(0, y + 0.17, 0.862))
    # Kumis: 3 per sisi, TIPIS dan MELENGKUNG (kurva Bezier, bukan stik lurus)
    # v3.1: LEBIH PENDEK (berakhir di x ±0.14, tidak menjulur melewati kepala)
    # dan lebih tipis — di v3 kumis terbaca seperti jarum putih panjang.
    whiskers = []
    for sgn, nm in ((-1, "L"), (1, "R")):
        for i, wz in enumerate((0.885, 0.872, 0.858)):
            w = curve_arc(
                "Kumis" + nm + str(i),
                [(sgn * 0.05, y + 0.125, wz),
                 (sgn * 0.10, y + 0.14, wz + 0.003),
                 (sgn * 0.14, y + 0.148, wz + 0.006)],
                0.0012, whisker_mat)
            whiskers.append(w)
    parts["whiskers"] = whiskers

    # --- Ekor (sisi +X = kiri gambar, melengkung ke atas sampai setinggi
    # kepala — terlihat jelas di target) --------------------------------------
    # v3.3: SATU KURVA HALUS (bukan bola-bola) — kurva Bezier dengan bevel +
    # taper (menipis ke ujung), supaya ekor terbaca sebagai ekor felt yang
    # lembut, bukan tusuk dango. Bentuk: keluar dari belakang badan lalu
    # melengkung TEGAK ke atas (ujung hampir vertikal), seperti target.
    tail_pts = [(0.16, y - 0.08, 0.24), (0.25, y - 0.11, 0.36),
                (0.315, y - 0.12, 0.52), (0.33, y - 0.11, 0.68),
                (0.29, y - 0.09, 0.80)]
    tail_curve = curve_arc("Ekor", tail_pts, 0.030, felt)
    # Taper: radius 1.0 di pangkal -> 0.6 di ujung.
    taper_cu = bpy.data.curves.new("EkorTaper", 'CURVE')
    taper_cu.dimensions = '2D'
    tsp = taper_cu.splines.new('BEZIER')
    tsp.bezier_points.add(2)
    for bp, pt in zip(tsp.bezier_points,
                      [(0, 1.0, 0), (0.5, 0.78, 0), (1, 0.48, 0)]):
        bp.co = pt
        bp.handle_left_type = 'AUTO'
        bp.handle_right_type = 'AUTO'
    taper_ob = bpy.data.objects.new("EkorTaper", taper_cu)
    bpy.context.collection.objects.link(taper_ob)
    taper_ob.hide_render = True
    tail_curve.data.taper_object = taper_ob
    # Bola kecil di ujung supaya ujung ekor membulat (bukan cap datar).
    tail_tip = ball("EkorUjung", (0.29, y - 0.09, 0.80),
                    (0.020, 0.020, 0.020), felt, seg=16, rings=10)
    parts["tail"] = [tail_curve, tail_tip]
    # v4: cangkang fuzz ekor — duplikat kurva dengan bevel lebih besar +
    # material fuzz, supaya siluet ekor juga berbulu.
    tail_fuzz = tail_curve.copy()
    tail_fuzz.data = tail_curve.data.copy()
    tail_fuzz.data.bevel_depth = 0.030 + 0.008
    tail_fuzz.data.materials.clear()
    tail_fuzz.data.materials.append(fuzz)
    bpy.context.collection.objects.link(tail_fuzz)
    parts["tail"].append(tail_fuzz)

    # --- Lengan + telapak ----------------------------------------------------
    # v3: lengan LEBIH PANJANG (0.31) supaya mencapai mangkuk/ketel dari
    # belakang meja sambil berdiri. Telapak TEPAT di ujung tulang (tail).
    arms = {}
    for sgn, nm in ((-1, "L"), (1, "R")):
        ax = sgn * 0.21
        arm = ball("Lengan" + nm, (ax, y + 0.02, 0.52),
                   (0.041, 0.041, 0.17), felt)
        paw = ball("Telapak" + nm, (sgn * 0.28, y, 0.38),
                   (0.042, 0.042, 0.042), felt, seg=20, rings=12)
        arms[nm] = (arm, paw)
    parts["arms"] = arms

    # --- Celemek hijau tua ---------------------------------------------------
    # v3: celemek menutupi dada+perut (z 0.39-0.73), terlihat jelas di atas
    # meja; bawahnya terlihat di kolong meja (meja berkaki, tanpa panel depan).
    parts["apron"] = box("Celemek", (0, y + 0.148, 0.55),
                         (0.29, 0.030, 0.38), apron, bevel=0.012)
    for sgn, nm in ((-1, "L"), (1, "R")):
        st = box("TaliCelemek" + nm, (sgn * 0.082, y + 0.112, 0.70),
                 (0.045, 0.030, 0.20), apron, bevel=0.006)
        st.rotation_euler = (-0.30, 0, 0)
        parts["strap_" + nm] = st
    # Saku diberi bingkai hijau muda + bidang dalam hijau tua supaya terbaca
    # sebagai saku kain, bukan balok datar menyatu dengan celemek.
    parts["pocket"] = box("SakuCelemek", (0.025, y + 0.168, 0.565),
                          (0.125, 0.014, 0.105), apron_light, bevel=0.006)
    parts["pocket_inner"] = box("SakuCelemekDalam", (0.025, y + 0.176, 0.565),
                                (0.105, 0.010, 0.086), apron, bevel=0.005)
    parts["hem"] = box("KelimanCelemek", (0, y + 0.166, 0.372),
                       (0.29, 0.010, 0.012), apron_light)

    # --- Cangkang fuzz v4.2 --------------------------------------------------
    # Siluet berbulu: duplikat mesh diperbesar + material fuzz transparan.
    # TIDAK di moncong (wajah harus tetap bersih: mata/hidung/mulut/kumis)
    # dan TIDAK di celemek (kain tenun, bukan wol). Cangkang di-parent ke
    # tulang yang sama dengan sumbernya (lihat daftar shell_links di bawah).
    shell_links = []

    def _shell(obj, grow, bone):
        sh = fuzz_shell(obj, grow, fuzz)
        shell_links.append((sh, bone))
        return sh

    _shell(parts["head"], 1.06, "Head")
    _shell(parts["body"], 1.06, "Spine")
    _shell(parts["ear_L"], 1.06, "Head")
    _shell(parts["ear_R"], 1.06, "Head")
    for nm, (a, p) in parts["arms"].items():
        _shell(a, 1.08, "Arm." + nm)
        _shell(p, 1.08, "Arm." + nm)
    for k in ("leg_L", "leg_R", "foot_l", "foot_r"):
        _shell(parts[k], 1.08, "Root")
    _shell(parts["tail"][1], 1.08, "Tail")

    # --- Armature / rig ------------------------------------------------------
    arm_data = bpy.data.armatures.new("RigKucing")
    arm = bpy.data.objects.new("RigKucing", arm_data)
    bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')

    def add_bone(name, head, tail, parent=None):
        b = arm_data.edit_bones.new(name)
        b.head = head
        b.tail = tail
        if parent is not None:
            b.parent = arm_data.edit_bones[parent]
        return b

    add_bone("Root", (0, y, 0.02), (0, y, 0.30))
    add_bone("Spine", (0, y, 0.30), (0, y, 0.62), "Root")
    add_bone("Head", (0, y, 0.62), (0, y, 0.90), "Spine")
    # Lengan: -X = kiri kucing = kanan gambar (tangan aktif, pegang alat)
    add_bone("Arm.L", (-0.15, y, 0.66), (-0.28, y, 0.38), "Spine")
    # +X = kanan kucing = kiri gambar
    add_bone("Arm.R", (0.15, y, 0.66), (0.28, y, 0.38), "Spine")
    add_bone("Tail", (0.18, y - 0.05, 0.30), (0.30, y - 0.12, 0.78), "Root")
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()

    # Bone parenting: tiap mesh mengikuti SATU tulang (tanpa weight).
    def parent_to_bone(obj, bone_name):
        pb = arm.pose.bones[bone_name]
        pb.rotation_mode = 'XYZ'
        obj.parent = arm
        obj.parent_type = 'BONE'
        obj.parent_bone = bone_name
        # MPI tulang ber-origin di UJUNG tulang (tail): MPI = inv(bone_world @ T(0,L,0)).
        # Terverifikasi vs parent_set operator (diff 7e-8). MPI=bone_world^-1 saja
        # membuat mesh meleset ~1 panjang tulang ke arah rotasi.
        bone_world = arm.matrix_world @ pb.matrix
        L = arm.data.bones[bone_name].length
        obj.matrix_parent_inverse = (bone_world @ Matrix.Translation((0, L, 0))).inverted()

    spine_parts = ["body", "apron", "pocket", "pocket_inner", "hem",
                   "strap_L", "strap_R"]
    for k in spine_parts:
        parent_to_bone(parts[k], "Spine")
    head_parts = ["head", "muzzle", "ear_L", "ear_R", "ear_in_L", "ear_in_R",
                  "nose", "mouth"] + ["whiskers"]
    for k in head_parts:
        v = parts[k]
        if isinstance(v, list):
            for o in v:
                parent_to_bone(o, "Head")
        else:
            parent_to_bone(v, "Head")
    for o in parts["eyes_open"]:
        parent_to_bone(o, "Head")
    for o in parts["eyes_closed"]:
        parent_to_bone(o, "Head")
    for o in parts["tail"]:
        parent_to_bone(o, "Tail")
    for o in (parts["foot_l"], parts["foot_r"],
              parts["leg_L"], parts["leg_R"]):
        parent_to_bone(o, "Root")
    for nm, (a, p) in parts["arms"].items():
        parent_to_bone(a, "Arm." + nm)
        parent_to_bone(p, "Arm." + nm)
    for sh, bone in shell_links:
        parent_to_bone(sh, bone)
    bpy.context.view_layer.update()
    # v3: kucing BERDIRI di lantai — TIDAK ada lagi lift +0.22 / bangku.
    # Meja diturunkan ke z 0.55 (setinggi pinggang kucing) sehingga lengan
    # 0.31 mencapai mangkuk/ketel dari belakang meja.
    bpy.context.view_layer.update()
    print("[build_cat] armature: %d tulang, %d objek"
          % (len(arm_data.bones), len(bpy.context.scene.objects)))
    return {"armature": arm, "parts": parts}


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_cat()
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("[build_cat] tersimpan:", OUT_BLEND)


if __name__ == "__main__":
    main()
