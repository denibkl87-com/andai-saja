# build_set.py
# Set meja matcha — dibangun dari nol via skrip (tanpa .blend).
# Dijalankan headless:  blender -b --python build_set.py
# Bisa juga di-import: build_set() mengembalikan dict objek.
#
# Isi meja (SEMUA sudah ada di meja sejak adegan 1 — tidak ada alat yang
# teleport/muncul tiba-tiba, perbaikan dari video AI):
#   meja kayu, mangkuk matcha (chawan) + bubuk + busa, sendok bambu
#   (chashaku) + kaleng matcha + tutup, whisk bambu (chasen) + wadah
#   keramiknya (kusenaoshi), ketel kuningan + tatakan kayu, kain alas,
#   jendela + tetes hujan + latar biru-abu, lampu hangat.
# Koordinat: meja di y ~ 0, permukaan meja z = 0.55. Kucing di y = -0.55
# (berdiri di lantai di belakang meja).

import bpy
import math
import os
import random
from mathutils import Vector

BASE = os.path.dirname(os.path.abspath(__file__))
OUT_BLEND = os.path.join(BASE, "kucing-matcha-set.blend")

TABLE_Z = 0.55  # permukaan meja (v3: setinggi pinggang kucing berdiri)


# ----------------------------------------------------------------------------
# Util (duplikasi kecil dari build_cat supaya file ini berdiri sendiri)
# ----------------------------------------------------------------------------
def srgb_to_linear(hexcolor):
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


def plain_material(name, hexcolor, roughness=0.8, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*srgb_to_linear(hexcolor), 1.0)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Metallic", metallic)
    return mat


def wood_material(name, hexcolor, noise_scale=8.0, bump=0.15):
    mat = plain_material(name, hexcolor, roughness=0.75)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    nt = mat.node_tree.nodes.new("ShaderNodeTexNoise")
    nt.inputs["Scale"].default_value = noise_scale
    nt.inputs["Detail"].default_value = 2.0
    mix = mat.node_tree.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = 'MULTIPLY'
    mix.inputs["Fac"].default_value = 0.55
    mix.inputs[1].default_value = (*srgb_to_linear(hexcolor), 1.0)
    mix.inputs[2].default_value = (0.72, 0.58, 0.46, 1.0)
    mat.node_tree.links.new(nt.outputs["Fac"], mix.inputs["Fac"])
    mat.node_tree.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    bump_n = mat.node_tree.nodes.new("ShaderNodeBump")
    bump_n.inputs["Strength"].default_value = bump
    bump_n.inputs["Distance"].default_value = 0.02
    mat.node_tree.links.new(nt.outputs["Fac"], bump_n.inputs["Height"])
    mat.node_tree.links.new(bump_n.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def glass_material(name, color="#CFE0EA", transmission=1.0, roughness=0.06,
                   alpha=0.25):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*srgb_to_linear(color), 1.0)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Transmission Weight", transmission)
    set_input(bsdf, "Alpha", alpha)
    try:
        mat.surface_render_method = 'BLENDED'
    except Exception:
        pass
    try:
        mat.blend_method = 'BLEND'
    except Exception:
        pass
    return mat


def steam_material(name):
    """Uap stop-motion: putih translusen polos. Noise alpha membuat
    gumpalan terbaca seperti balon tutul di depan wajah, jadi tidak dipakai."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (1, 1, 1, 1)
    set_input(bsdf, "Roughness", 1.0)
    set_input(bsdf, "Alpha", 0.22)
    set_input(bsdf, "Emission Color", (1, 0.96, 0.90, 1.0))
    set_input(bsdf, "Emission Strength", 0.10)
    try:
        mat.surface_render_method = 'BLENDED'
    except Exception:
        pass
    try:
        mat.blend_method = 'BLEND'
    except Exception:
        pass
    return mat

def emissive_material(name, hexcolor, strength=3.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*srgb_to_linear(hexcolor), 1.0)
    set_input(bsdf, "Emission Color", (*srgb_to_linear(hexcolor), 1.0))
    set_input(bsdf, "Emission Strength", strength)
    set_input(bsdf, "Roughness", 0.4)
    return mat


def ball(name, loc, scale, mat, seg=24, rings=12):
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


def plane(name, loc, size, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = (size[0], size[1], 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat is not None:
        o.data.materials.append(mat)
    return o


# ----------------------------------------------------------------------------
# Bangun set
# ----------------------------------------------------------------------------
def build_set():
    wood = wood_material("KayuMeja", "#7A4B26", noise_scale=6.0)
    wood_dark = wood_material("KayuGelap", "#46301F", noise_scale=10.0)
    floor_mat = wood_material("LantaiKayu", "#513722", noise_scale=12.0)
    ceramic = plain_material("KeramikCoklat", "#7B5A3E", roughness=0.55)
    ceramic_rim = plain_material("KeramikKrem", "#C9B18C", roughness=0.5)
    celadon = plain_material("Seladon", "#A9B8A2", roughness=0.45)
    bamboo = wood_material("Bambu", "#C9A96A", noise_scale=20.0, bump=0.05)
    bamboo_light = plain_material("BambuMuda", "#D9BE85", roughness=0.7)
    brass = plain_material("Kuningan", "#C09A45", roughness=0.28, metallic=0.9)
    metal = plain_material("KalengLogam", "#8A9A8C", roughness=0.3, metallic=0.85)
    cloth_mat = plain_material("KainKrem", "#D8CDB8", roughness=1.0)
    matcha_powder = plain_material("BubukMatcha", "#7C9A3E", roughness=1.0)
    matcha_liquid = plain_material("MatchaCair", "#86B04A", roughness=0.35)
    foam_mat = plain_material("BusaMatcha", "#B9D97A", roughness=0.5)
    glass = glass_material("KacaJendela")
    drop_mat = glass_material("TetesHujan", "#D5E5F0", transmission=1.0,
                              roughness=0.02, alpha=0.6)
    # Langit dibuat EMISIF (backdrop yang tidak menerima cahaya) — v3.1:
    # cahaya kunci yang masuk lewat lubang jendela membuat tambalan terang
    # diagonal + lingkaran di langit biasa; langit emisif selalu rata.
    sky = emissive_material("LangitHujan", "#40566B", strength=0.68)
    tree_mat = plain_material("PohonBlur", "#46543F", roughness=1.0)
    lamp_shade = plain_material("KapLampu", "#E8C98F", roughness=0.8)
    bulb = emissive_material("BohlamHangat", "#FFC46B", strength=4.0)

    z = TABLE_Z
    out = {}

    # --- Lantai + dinding belakang -------------------------------------------
    out["floor"] = plane("Lantai", (0, 0.5, 0.0), (9.0, 9.0), floor_mat)
    # Dinding: 4 panel di sekeliling lubang jendela (x -0.79..0.79,
    # z 0.46..2.24). Dulu satu plane utuh MENUTUPI langit di balik jendela,
    # sehingga yang terlihat lewat kaca hanya dinding gelap + pantulan aneh.
    out["wall_l"] = plane("DindingKiri", (-2.145, -1.70, 1.4), (2.71, 3.2),
                          wood_dark, rot=(math.pi / 2, 0, 0))
    out["wall_r"] = plane("DindingKanan", (2.145, -1.70, 1.4), (2.71, 3.2),
                          wood_dark, rot=(math.pi / 2, 0, 0))
    out["wall_b"] = plane("DindingBawah", (0, -1.70, 0.13), (1.58, 0.66),
                          wood_dark, rot=(math.pi / 2, 0, 0))
    out["wall_t"] = plane("DindingAtas", (0, -1.70, 2.62), (1.58, 0.76),
                          wood_dark, rot=(math.pi / 2, 0, 0))
    # Dinding: plane diputar 90° sumbu X -> menghadap +Y (ke kamera).

    # --- Meja -----------------------------------------------------------------
    out["table"] = box("Meja", (0, 0, z - 0.03), (1.7, 0.95, 0.06),
                       wood, bevel=0.008)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box("KakiMeja%d%d" % (sx, sy),
                (sx * 0.75, sy * 0.38, (z - 0.06) / 2),
                (0.08, 0.08, z - 0.06), wood_dark)
    out["table_front"] = box("PanelDepanMeja", (0, 0.405, 0.34),
                             (1.7, 0.05, 0.42), wood_dark, bevel=0.006)

    # --- Jendela (di dinding, di belakang kucing) -----------------------------
    win_y = -1.68
    win_cx, win_cz = 0.0, 1.35
    frame_mat = wood_dark
    # Rangka luar: 2 vertikal + 2 horizontal + 1 vertikal tengah + 1 horizontal tengah
    box("JendelaKiri", (win_cx - 0.75, win_y, win_cz), (0.08, 0.06, 1.70), frame_mat)
    box("JendelaKanan", (win_cx + 0.75, win_y, win_cz), (0.08, 0.06, 1.70), frame_mat)
    box("JendelaAtas", (win_cx, win_y, win_cz + 0.85), (1.58, 0.06, 0.08), frame_mat)
    box("JendelaBawah", (win_cx, win_y, win_cz - 0.85), (1.58, 0.06, 0.08), frame_mat)
    box("JendelaTengahV", (win_cx, win_y, win_cz), (0.05, 0.05, 1.62), frame_mat)
    box("JendelaTengahH", (win_cx, win_y, win_cz), (1.42, 0.05, 0.05), frame_mat)
    out["glass"] = plane("Kaca", (win_cx, win_y + 0.01, win_cz),
                         (1.42, 1.62), glass, rot=(math.pi / 2, 0, 0))
    # Latar luar: langit hujan lembut (bidang besar supaya tepinya tidak
    # masuk frame; v3: TIDAK ada lagi bola pohon — bola pohon yang terang
    # terbaca sebagai lingkaran datar besar di jendela).
    out["sky"] = plane("Langit", (0, -2.6, 1.4), (8.0, 6.0), sky,
                       rot=(math.pi / 2, 0, 0))
    # Tetes hujan di kaca: butiran terang kecil (material nyaris opak,
    # bukan kaca transmisi — transmisi membuat tetes terbaca gelap berlubang)
    drop_mat = plain_material("TetesHujan", "#AFC6D8", roughness=0.08)
    random.seed(7)
    drops = []
    for i in range(40):
        dx = random.uniform(-0.65, 0.65)
        dz = random.uniform(0.6, 2.1)
        r = random.uniform(0.008, 0.016)
        d = ball("Tetes%d" % i, (dx, win_y + 0.02, dz),
                 (r, r * 0.4, r * 1.4), drop_mat, seg=12, rings=8)
        drops.append(d)
    out["drops"] = drops
    sliders = []
    for i in range(6):
        dx = random.uniform(-0.6, 0.6)
        dz = random.uniform(1.2, 2.0)
        s = cyl("TetesJalan%d" % i, (dx, win_y + 0.02, dz),
                0.004, 0.14, drop_mat, vertices=8)
        sliders.append(s)
    out["sliders"] = sliders

    # --- Lampu hangat: TIDAK ada objek lampu di frame (jendela mengisi
    # seluruh lebar frame — lampu latar di luar frame). Cahaya hangat hanya
    # dari point light "LampuMeja" di animate.py. ------------------------------

    # --- Kain alas (kiri mangkuk) ----------------------------------------------
    out["cloth"] = box("KainAlas", (0.32, -0.18, z + 0.006),
                       (0.26, 0.20, 0.012), cloth_mat, bevel=0.004)

    # --- Mangkuk matcha (chawan) — v3: LEBIH KECIL relatif terhadap kucing ---
    bowl = cone("Mangkuk", (0.02, -0.18, z + 0.045), 0.06, 0.085, 0.09,
                ceramic, vertices=32)
    out["bowl"] = bowl
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.085, minor_radius=0.010, major_segments=32,
        minor_segments=12, location=(0.02, -0.18, z + 0.09))
    rim = bpy.context.active_object
    rim.name = "BibirMangkuk"
    rim.data.materials.append(ceramic_rim)
    out["bowl_rim"] = rim
    out["bowl_foot"] = cyl("KakiMangkuk", (0.02, -0.18, z + 0.007),
                           0.04, 0.014, ceramic_rim, vertices=24)
    # Permukaan matcha di dalam mangkuk (cakram hijau)
    out["matcha"] = cyl("Matcha", (0.02, -0.18, z + 0.091), 0.072, 0.008,
                        matcha_powder, vertices=32)
    # Gundukan bubuk (tumbuh saat adegan 1-2)
    out["powder_mound"] = ball("GundukanBubuk", (0.02, -0.18, z + 0.098),
                               (0.04, 0.04, 0.015), matcha_powder,
                               seg=20, rings=10)
    out["powder_mound"].scale = (0.3, 0.3, 0.3)
    # Busa (muncul saat adegan 5)
    foam = []
    random.seed(21)
    for i in range(12):
        a = random.uniform(0, 6.283)
        rr = random.uniform(0.0, 0.05)
        fx = 0.02 + math.cos(a) * rr
        fy = -0.18 + math.sin(a) * rr
        fr = random.uniform(0.008, 0.014)
        f = ball("Busa%d" % i, (fx, fy, z + 0.097), (fr, fr, fr * 0.6),
                 foam_mat, seg=12, rings=8)
        f.scale = (0.001, 0.001, 0.001)
        foam.append(f)
    out["foam"] = foam
    out["matcha_liquid_mat"] = matcha_liquid

    # --- Kaleng matcha + tutup --------------------------------------------------
    # v3.1: kaleng digeser sedikit ke depan-tengah supaya tidak bersentuhan
    # dengan ketel yang digeser mendekat.
    out["can"] = cyl("KalengMatcha", (-0.32, -0.02, z + 0.05), 0.06, 0.10,
                     metal, vertices=28)
    out["can_powder"] = cyl("BubukKaleng", (-0.32, -0.02, z + 0.098),
                            0.052, 0.008, matcha_powder, vertices=24)
    out["can_lid"] = cyl("TutupKaleng", (-0.32, 0.16, z + 0.006), 0.066, 0.012,
                         metal, vertices=28)
    out["can_lid"].rotation_euler = (0.08, 0.05, 0)

    # --- Sendok bambu (chashaku) ------------------------------------------------
    # Dibuat sebagai satu grup: gagang + ujung sendok + bubuk di sendok.
    # Posisi awal: DI TANGAN kiri kucing (adegan 1) — diatur di animate.py.
    shaft = cyl("ChashakuGagang", (0, 0, 0), 0.011, 0.20, bamboo, vertices=12)
    scoop = ball("ChashakuSendok", (0, 0, 0.115), (0.030, 0.020, 0.012),
                 bamboo, seg=16, rings=8)
    scoop_powder = ball("BubukSendok", (0, 0, 0.128),
                        (0.020, 0.014, 0.008), matcha_powder, seg=12, rings=8)
    # Parent ke gagang supaya bergerak satu kesatuan (origin gagang = tengah).
    for o in (scoop, scoop_powder):
        o.parent = shaft
        o.matrix_parent_inverse = shaft.matrix_world.inverted()
    out["chashaku"] = shaft
    out["chashaku_powder"] = scoop_powder

    # --- Whisk bambu (chasen) + wadahnya -----------------------------------------
    # v3: chasen yang BENAR — kerucut ~24 bilah tipis yang mengembang
    # (bukan 3-4 jarum putih) + benang gelap pengikat di pangkal bilah.
    # Posisi awal: tergeletak di kain (adegan 1-4) — diatur di animate.py.
    handle = cyl("ChasenGagang", (0, 0, 0), 0.016, 0.06, bamboo, vertices=12)
    bristle_cone = cone("ChasenBulu", (0, 0, 0.068), 0.042, 0.010, 0.085,
                        bamboo_light, vertices=20)
    bristles = []
    for i in range(24):
        a = i / 24.0 * 6.283
        bx = math.cos(a) * 0.030
        by = math.sin(a) * 0.030
        b = box("ChasenBulu%d" % i, (bx, by, 0.068),
                (0.0035, 0.0035, 0.085), bamboo_light)
        b.rotation_euler = (math.sin(a) * 0.22, -math.cos(a) * 0.22, 0)
        bristles.append(b)
    # Benang pengikat gelap di pangkal bilah
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.026, minor_radius=0.004, major_segments=20,
        minor_segments=8, location=(0, 0, 0.04))
    string_ring = bpy.context.active_object
    string_ring.name = "BenangChasen"
    string_ring.data.materials.append(
        plain_material("BenangGelap", "#2A2018", roughness=0.9))
    for o in [bristle_cone] + bristles + [string_ring]:
        o.parent = handle
        o.matrix_parent_inverse = handle.matrix_world.inverted()
    out["chasen"] = handle
    out["chasen_bristles"] = bristles
    # Wadah keramik chasen (kusenaoshi) — selalu di meja sejak awal
    out["holder"] = cyl("WadahChasen", (0.30, -0.02, z + 0.04), 0.045, 0.08,
                        celadon, vertices=24)
    out["holder_rim"] = cyl("BibirWadah", (0.30, -0.02, z + 0.08), 0.047,
                            0.01, ceramic_rim, vertices=24)

    # --- Ketel kuningan + tatakan (selalu di meja sejak awal) ----------------------
    # v3.1: ketel digeser mendekat (x -0.38) supaya tidak terpotong tepi frame
    # saat kamera mendekat.
    trivet = box("TatakanKetel", (-0.42, -0.30, z + 0.01),
                 (0.30, 0.24, 0.02), wood_dark, bevel=0.005)
    out["trivet"] = trivet
    kettle_body = ball("Ketel", (-0.42, -0.30, z + 0.12),
                       (0.10, 0.10, 0.088), brass, seg=28, rings=16)
    kettle_lid = cyl("TutupKetel", (-0.42, -0.30, z + 0.205), 0.045, 0.015,
                     brass, vertices=20)
    kettle_knob = ball("KenopKetel", (-0.42, -0.30, z + 0.22),
                       (0.013, 0.013, 0.013), wood_dark, seg=12, rings=8)
    # Cerat (spout): kerucut miring ke arah mangkuk (kiri-atas)
    # v3.2: cerat DIPANJANGKAN (0.13 -> 0.17) supaya ujungnya mencapai mangkuk
    # saat ketel digeser menjauh dari wajah ketika menuang.
    spout = cone("CeratKetel", (-0.33, -0.28, z + 0.15), 0.028, 0.008, 0.17,
                 brass, vertices=16, rot=(0, 0, 0.9))
    spout.rotation_euler = (0.0, 1.0, 0.0)
    # Gagang atas: torus BERDIRI (bidang Y-Z) melengkung di atas tutup ketel,
    # seperti target — v2 torus mendatar sehingga terbaca aneh.
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.07, minor_radius=0.011, major_segments=24,
        minor_segments=10, location=(-0.42, -0.30, z + 0.20))
    khandle = bpy.context.active_object
    khandle.name = "GagangKetel"
    khandle.rotation_euler = (0, math.pi / 2, 0)
    khandle.data.materials.append(wood_dark)
    kettle_parts = [kettle_body, kettle_lid, kettle_knob, spout, khandle]
    # Parent semua bagian ketel ke badan (origin badan = pusat gerak)
    for o in kettle_parts[1:]:
        o.parent = kettle_body
        o.matrix_parent_inverse = kettle_body.matrix_world.inverted()
    out["kettle"] = kettle_body
    out["kettle_parts"] = kettle_parts

    # --- Aliran air (muncul saat menuang) + aliran bubuk -------------------------
    water = cyl("AliranAir", (0.30, 0.05, z + 0.55), 0.018, 0.5,
                plain_material("AirTuangan", "#DFF3FF", roughness=0.15),
                vertices=10)
    water.scale = (1, 1, 0.001)
    out["water"] = water
    powder_stream = cone("AliranBubuk", (0.10, 0.10, z + 0.35), 0.012, 0.004,
                         0.25, matcha_powder, vertices=10)
    powder_stream.scale = (1, 1, 0.001)
    out["powder_stream"] = powder_stream

    # --- Uap (3 bidang transparan di atas mangkuk) --------------------------------
    steam_mat = steam_material("UapMatcha")
    steams = []
    # Gumpalan uap stop-motion (ellipsoid lembut), bukan kartu noise yang
    # terbaca sebagai persegi piksel di depan wajah.
    for i, (sx, sy, sz, ss) in enumerate((
            (-0.13, -0.19, z + 0.08, (0.030, 0.022, 0.045)),
            (-0.08, -0.17, z + 0.12, (0.038, 0.026, 0.058)),
            (-0.15, -0.20, z + 0.16, (0.046, 0.030, 0.070)))):
        p = ball("Uap%d" % i, (sx, sy, sz), ss, steam_mat,
                 seg=20, rings=12)
        p.scale = (0.001, 0.001, 0.001)
        steams.append(p)
    out["steam"] = steams
    out["steam_mat"] = steam_mat

    # Parent isi mangkuk ke mangkuk supaya terangkat bersama (adegan 6-7)
    for k in ("bowl_rim", "bowl_foot", "matcha", "powder_mound"):
        o = out[k]
        o.parent = bowl
        o.matrix_parent_inverse = bowl.matrix_world.inverted()
    for f in out["foam"]:
        f.parent = bowl
        f.matrix_parent_inverse = bowl.matrix_world.inverted() @ f.matrix_world

    print("[build_set] %d objek set" % len(bpy.context.scene.objects))

    return out


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_set()
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("[build_set] tersimpan:", OUT_BLEND)


if __name__ == "__main__":
    main()
