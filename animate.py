# animate.py
# Kucing matcha felt — animasi stop-motion 7 adegan, ~27 detik, 12 fps STEPPED.
# Dijalankan headless:  blender -b --python animate.py
# Hasil: kucing-matcha.blend (scene lengkap + semua keyframe) di folder yang sama.
# Bisa juga di-import: build_scene() + animate_all(data).
#
# Aturan gerak: SEMUA f-curve di-set interpolasi CONSTANT di akhir
# (gerakan patah khas stop motion). Kunci pose tiap 2-6 frame.
# Pose tulang memakai pola set_bone_direction yang terverifikasi di
# render_roblox_v2f.py: tulang diarahkan ke TITIK/ARAH dunia (bukan Euler
# mentah — Euler tulang berlaku di ruang lokal tulang sehingga arahnya
# meleset). Urutan pose: Spine -> Head -> Arm.L -> Arm.R -> Tail
# (induk dulu, baru anak, karena arah anak dihitung dari matriks induk).
# Alur mengikuti video referensi Afif (26,8 dtk), dengan PERBAIKAN:
#   - TIDAK ada tangan manusia: kucing memegang semua alat sendiri.
#   - Ketel + semua alat SUDAH ada di meja sejak adegan 1 (tidak teleport).
# Total: 324 frame (0-323) @ 12 fps = 27,0 detik, 720x1280.
#
# Posisi penting (dunia): mangkuk (0.02,-0.18), kaleng (-0.28,-0.18),
# ketel istirahat (-0.45,-0.28), wadah chasen (0.30,-0.02),
# kain+chasen awal (0.32,-0.18), lampu latar (-1.45,-1.55).
# Kucing di y=-0.55 menghadap +Y (kamera). Arm.L = kiri kucing = kanan
# gambar (tangan aktif, pegang chashaku/chasen). Arm.R = kanan kucing.

import bpy
import math
import os
import sys
from mathutils import Vector, Matrix, Quaternion

BASE = os.path.dirname(os.path.abspath(__file__))
if BASE not in sys.path:
    sys.path.insert(0, BASE)

import build_cat
import build_set

OUT_BLEND = os.path.join(BASE, "kucing-matcha.blend")
FPS = 12
TOTAL_FRAMES = 324  # 27 detik x 12 fps, frame 0-323

# Adegan (frame): 1:0-47, 2:48-83, 3:84-131, 4:132-179, 5:180-227,
# 6:228-275, 7:276-323

POSE_ORDER = ("Spine", "Head", "Arm.L", "Arm.R", "Tail")

# Arah / titik bidik (ruang DUNIA; aim_at mengubah ke ruang armature).
LEAN = (0.0, 0.20, 0.98)          # condong ringan; bungkuk lama menutup wajah
UPRIGHT = (0.0, 0.0, 1.0)         # badan tegak
LOOK_BOWL = (-0.04, -0.30, 0.94)  # arah tulang kepala: menunduk ringan saja
LOOK_FWD = (0.0, -0.36, 0.96)     # hampir tegak, wajah ke kamera
REST_L = (-0.55, 0.0, -0.83)      # lengan kiri turun ke samping
REST_R = (0.55, 0.0, -0.83)       # lengan kanan turun ke samping
CAN_PT = (-0.26, -0.14, 0.72)     # di atas kaleng matcha
BOWL_PT = (0.02, -0.18, 0.72)     # di atas mangkuk
BOWL_L = (-0.12, -0.18, 0.70)     # bibir kiri mangkuk
BOWL_R = (0.14, -0.18, 0.70)      # bibir kanan mangkuk
BOWL_LIFT_L = (-0.12, -0.18, 0.78)  # bibir kiri mangkuk saat terangkat
BOWL_LIFT_R = (0.14, -0.18, 0.78)   # bibir kanan mangkuk saat terangkat
CHASEN_HOLD = (0.02, -0.18, 0.74)  # gagang chasen saat mengocok (dua tangan)
KETTLE_H = (-0.38, -0.28, 0.78)   # gagang ketel di tatakan
KETTLE_POUR = (-0.15, -0.21, 0.78)  # gagang ketel saat menuang
CLOTH_PT = (0.32, -0.18, 0.62)    # chasen di kain
TAIL_REST = (0.42, -0.08, 0.86)


# ----------------------------------------------------------------------------
# Scene: dunia, cahaya, kamera, render
# ----------------------------------------------------------------------------
def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()


def setup_world_lights_camera():
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 720
    scene.render.resolution_y = 1280
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_start = 0
    scene.frame_end = TOTAL_FRAMES - 1
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 90
    scene.render.filepath = os.path.join(BASE, "frames", "frame_####")
    # Warna referensi hangat dan jenuh; AgX + kontras menahan krem pucat.
    try:
        scene.view_settings.view_transform = 'Standard'
        scene.view_settings.look = 'None'
        scene.view_settings.exposure = -0.12
        scene.view_settings.gamma = 1.0
    except Exception:
        pass
    eevee = scene.eevee
    if hasattr(eevee, 'taa_render_samples'):
        eevee.taa_render_samples = 32
    if hasattr(eevee, 'use_soft_shadows'):
        eevee.use_soft_shadows = True
    if hasattr(eevee, 'use_bloom'):
        eevee.use_bloom = True
        eevee.bloom_threshold = 1.0
        eevee.bloom_intensity = 0.25

    world = bpy.data.worlds.new("WorldMatcha")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.075, 0.045, 0.026, 1.0)
    bg.inputs["Strength"].default_value = 0.42
    scene.world = world

    def area(name, loc, target, energy, size, color):
        d = bpy.data.lights.new(name, type='AREA')
        d.energy = energy
        d.shape = 'DISK'
        d.size = size
        d.color = color
        o = bpy.data.objects.new(name, d)
        bpy.context.collection.objects.link(o)
        o.location = loc
        look_at(o, target)
        return o

    area("KunciHangat", (1.0, 1.8, 1.8), (0, -0.2, 0.7),
         210, 1.6, (1.0, 0.58, 0.28))
    area("CahayaJendela", (-0.9, -1.3, 1.7), (0, -0.3, 0.7),
         24, 2.0, (0.55, 0.68, 0.92))
    area("IsiDepan", (0, 2.2, 0.9), (0, -0.55, 0.85),
         30, 1.2, (1.0, 0.82, 0.64))
    pd = bpy.data.lights.new("LampuMeja", type='POINT')
    pd.energy = 28
    pd.color = (1.0, 0.52, 0.20)
    po = bpy.data.objects.new("LampuMeja", pd)
    bpy.context.collection.objects.link(po)
    po.location = (-1.45, -1.5, 1.35)

    cam_data = bpy.data.cameras.new("Kamera")
    cam_data.lens = 34
    cam_data.sensor_fit = 'VERTICAL'
    cam = bpy.data.objects.new("Kamera", cam_data)
    bpy.context.collection.objects.link(cam)
    # Kamera 8 detik: lebih dekat dan sedikit 3/4 seperti referensi.
    # Tepi bawah diarahkan ke permukaan meja agar kaki tidak menggantung
    # di kolong gelap dan lantai kosong tidak mendominasi frame.
    cam.location = (-0.12, 1.90, 1.20)
    look_at(cam, (-0.12, -0.30, 0.70))
    scene.camera = cam
    return cam


# ----------------------------------------------------------------------------
# Bangun scene lengkap
# ----------------------------------------------------------------------------
def build_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cat = build_cat.build_cat()
    st = build_set.build_set()
    cam = setup_world_lights_camera()

    # Material cakram matcha KHUSUS (bukan material bubuk bersama) supaya
    # warnanya bisa di-keyframe bubuk -> cair di adegan 5.
    disc = st["matcha"]
    disc_mat = bpy.data.materials.new("MatchaCakram")
    disc_mat.use_nodes = True
    bsdf = disc_mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (
        *build_cat.srgb_to_linear("#7C9A3E"), 1.0)
    try:
        bsdf.inputs["Roughness"].default_value = 1.0
    except Exception:
        pass
    disc.data.materials.clear()
    disc.data.materials.append(disc_mat)

    bpy.context.view_layer.update()
    print("[animate] scene dibangun: %d objek"
          % len(bpy.context.scene.objects))
    return {"cat": cat, "set": st, "camera": cam, "disc_mat": disc_mat}


# ----------------------------------------------------------------------------
# Pose tulang: arahkan tulang ke arah/titik dunia (pola terverifikasi v2f)
# ----------------------------------------------------------------------------
def aim_dir(arm, bone_name, target_dir, roll=0.0):
    """Arahkan ekor tulang ke target_dir (ruang armature)."""
    bone = arm.data.bones[bone_name]
    pb = arm.pose.bones[bone_name]
    R_rest = bone.matrix_local.to_3x3()
    if bone.parent:
        parent_pb = arm.pose.bones[bone.parent.name]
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
    if roll:
        R = R @ Quaternion((0.0, 1.0, 0.0), roll)
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = R
    bpy.context.view_layer.update()


def aim_at(arm, bone_name, target_point, roll=0.0):
    """Arahkan ekor tulang ke sebuah titik dunia.
    PERHATIAN: pb.head ada di RUANG ARMATURE, sedangkan target_point di
    RUANG DUNIA. Target diubah dulu ke ruang armature (v3: armature di
    z 0, jadi ruangnya sama — konversi tetap dilakukan supaya aman)."""
    bpy.context.view_layer.update()
    pb = arm.pose.bones[bone_name]
    head = Vector(pb.head)
    target_local = arm.matrix_world.inverted() @ Vector(target_point)
    aim_dir(arm, bone_name, target_local - head, roll)


def apply_pose(arm, frame, spec):
    """spec: tulang -> ("dir", arah, roll?) atau ("at", titik, roll?).
    Selalu sebutkan SEMUA tulang (Spine/Head/Arm.L/Arm.R/Tail) supaya
    rotasi induk yang dipakai anak selalu yang terbaru."""
    for bone in POSE_ORDER:
        if bone not in spec:
            continue
        kind, target = spec[bone][0], spec[bone][1]
        roll = spec[bone][2] if len(spec[bone]) > 2 else 0.0
        if kind == "dir":
            aim_dir(arm, bone, target, roll)
        else:
            aim_at(arm, bone, target, roll)
        arm.pose.bones[bone].keyframe_insert(
            data_path='rotation_quaternion', frame=frame)


def pose_and_tools(arm, frame, spec, tools):
    """Set pose tulang, lalu letakkan alat DI telapak (posisi dibaca dari
    matriks dunia telapak setelah update) dan keyframe semuanya.
    tools: list (obj_alat, obj_telapak, offset_xyz, rot_xyz)."""
    apply_pose(arm, frame, spec)
    bpy.context.view_layer.update()
    for tool, paw, off, rot in tools:
        p = paw.matrix_world.translation
        tool.location = (p.x + off[0], p.y + off[1], p.z + off[2])
        tool.rotation_euler = rot
        tool.keyframe_insert(data_path='location', frame=frame)
        tool.keyframe_insert(data_path='rotation_euler', frame=frame)


def work_pose(head=LOOK_BOWL, armL=None, armR=None, spine=LEAN,
              tail=TAIL_REST, head_roll=0.0):
    """Pose kerja standar: badan membungkuk, kepala ke mangkuk."""
    return {"Spine": ("dir", spine),
            "Head": ("at", head, head_roll),
            "Arm.L": armL if armL else ("dir", REST_L),
            "Arm.R": armR if armR else ("dir", REST_R),
            "Tail": ("dir", tail)}


# ----------------------------------------------------------------------------
# Helper keyframe objek
# ----------------------------------------------------------------------------
def key_loc(obj, frame, loc):
    obj.location = loc
    obj.keyframe_insert(data_path='location', frame=frame)


def key_rot(obj, frame, rot):
    obj.rotation_euler = rot
    obj.keyframe_insert(data_path='rotation_euler', frame=frame)


def key_scale(obj, frame, s):
    if isinstance(s, (int, float)):
        s = (s, s, s)
    obj.scale = s
    obj.keyframe_insert(data_path='scale', frame=frame)


def key_hide(obj, frame, hidden):
    obj.hide_render = hidden
    obj.keyframe_insert(data_path='hide_render', frame=frame)


def key_node(mat, node_name, input_name, frame, value):
    node = mat.node_tree.nodes[node_name]
    node.inputs[input_name].default_value = value
    node.inputs[input_name].keyframe_insert(data_path='default_value',
                                            frame=frame)


# ----------------------------------------------------------------------------
# Animasi 7 adegan
# ----------------------------------------------------------------------------
def animate_all(data):
    arm = data["cat"]["armature"]
    parts = data["cat"]["parts"]
    st = data["set"]
    paw_L = parts["arms"]["L"][1]
    paw_R = parts["arms"]["R"][1]
    bowl = st["bowl"]
    chashaku = st["chashaku"]
    chashaku_powder = st["chashaku_powder"]
    chasen = st["chasen"]
    kettle = st["kettle"]
    water = st["water"]
    powder_stream = st["powder_stream"]
    steam = st["steam"]
    steam_mat = st["steam_mat"]
    disc_bsdf = data["disc_mat"].node_tree.nodes["Principled BSDF"]

    # --- Keadaan awal (frame 0): semua alat di tempatnya ----------------------
    pose_and_tools(
        arm, 0, work_pose(armL=("at", CAN_PT), armR=("at", BOWL_R)),
        [(chashaku, paw_L, (0.0, 0.05, 0.06), (2.7, 0, -0.4))])
    key_loc(chasen, 0, (0.32, -0.18, 0.58))
    key_rot(chasen, 0, (1.57, 0, 0.5))
    key_loc(kettle, 0, (-0.38, -0.28, 0.67))
    key_rot(kettle, 0, (0, 0, 0))
    key_scale(st["powder_mound"], 0, 0.3)
    key_scale(chashaku_powder, 0, 1.0)
    key_scale(powder_stream, 0, 0.001)
    key_scale(water, 0, 0.001)
    for s in steam:
        key_scale(s, 0, 0.001)
    key_node(steam_mat, "Principled BSDF", "Alpha", 0, 0.0)
    for o in parts["eyes_closed"]:
        key_hide(o, 0, True)
    for o in parts["eyes_open"]:
        key_hide(o, 0, False)
    key_loc(bowl, 0, (0.02, -0.18, 0.60))
    key_rot(bowl, 0, (0, 0, 0))

    # --- ADEGAN 1 (0-47): menyendok bubuk dari kaleng ke mangkuk -------------
    # f8: celup sendok ke kaleng (tangan kiri turun sedikit)
    pose_and_tools(
        arm, 8, work_pose(armL=("at", (-0.26, -0.14, 0.66)),
                          armR=("at", BOWL_R)),
        [(chashaku, paw_L, (0.0, 0.05, 0.06), (2.75, 0, -0.4))])
    # f16: angkat sendok berisi bubuk
    pose_and_tools(
        arm, 16, work_pose(armL=("at", CAN_PT), armR=("at", BOWL_R)),
        [(chashaku, paw_L, (0.0, 0.05, 0.06), (2.6, 0, -0.45))])
    # f24: pindah ke atas mangkuk
    pose_and_tools(
        arm, 24, work_pose(armL=("at", BOWL_PT), armR=("at", BOWL_R)),
        [(chashaku, paw_L, (0.0, 0.05, 0.06), (2.6, 0, -0.3))])
    # f32: miringkan sendok, bubuk mulai jatuh
    pose_and_tools(
        arm, 32, work_pose(armL=("at", BOWL_PT), armR=("at", BOWL_R)),
        [(chashaku, paw_L, (0.0, 0.05, 0.06), (2.2, 0, -0.3))])
    key_scale(st["powder_mound"], 32, 0.55)
    key_scale(chashaku_powder, 32, 0.7)
    # f40: tahan
    pose_and_tools(
        arm, 40, work_pose(armL=("at", BOWL_PT), armR=("at", BOWL_R)),
        [(chashaku, paw_L, (0.0, 0.05, 0.06), (2.2, 0, -0.3))])
    key_scale(st["powder_mound"], 47, 0.7)
    key_scale(chashaku_powder, 47, 0.5)

    # --- ADEGAN 2 (48-83): bubuk masuk mangkuk, sendok diletakkan ------------
    pose_and_tools(
        arm, 48, work_pose(armL=("at", BOWL_PT), armR=("at", BOWL_R)),
        [(chashaku, paw_L, (0.0, 0.05, 0.06), (2.1, 0, -0.3))])
    key_scale(powder_stream, 48, 0.001)
    key_loc(powder_stream, 48, (0.02, -0.14, 0.72))
    key_rot(powder_stream, 48, (0.1, 0, 0))
    key_scale(powder_stream, 56, 1.0)
    key_scale(st["powder_mound"], 56, 0.9)
    key_scale(chashaku_powder, 64, 0.1)
    key_scale(st["powder_mound"], 64, 1.0)
    key_scale(powder_stream, 72, 0.001)
    pose_and_tools(
        arm, 72, work_pose(armL=("at", BOWL_PT), armR=("at", BOWL_R)),
        [(chashaku, paw_L, (0.0, 0.05, 0.06), (2.5, 0, -0.4))])
    # f76-83: sendok diletakkan di meja depan (tidak menumpuk chasen di kain)
    key_loc(chashaku, 76, (-0.05, -0.30, 0.68))
    key_rot(chashaku, 76, (2.2, 0, -0.2))
    apply_pose(arm, 76, work_pose(armL=("at", (-0.1, -0.25, 0.68)),
                                  armR=("at", BOWL_R)))
    key_loc(chashaku, 83, (0.20, -0.32, 0.565))
    key_rot(chashaku, 83, (1.57, 0, 0.5))
    apply_pose(arm, 83, work_pose(armL=("dir", REST_L),
                                  armR=("at", BOWL_R)))

    # --- ADEGAN 3 (84-131): angkat ketel, tuang air panas, uap naik ----------
    apply_pose(arm, 84, work_pose(head=(-0.35, -0.25, 0.88),
                                  armL=("at", KETTLE_H),
                                  armR=("at", BOWL_R)))
    key_loc(kettle, 84, (-0.38, -0.28, 0.67))
    # f92: ketel terangkat dari tatakan
    apply_pose(arm, 92, work_pose(head=(-0.35, -0.25, 0.88),
                                  armL=("at", (-0.23, -0.21, 0.88)),
                                  armR=("at", BOWL_R)))
    key_loc(kettle, 92, (-0.24, -0.21, 0.78))
    key_rot(kettle, 92, (0, 0.1, 0))
    # f100: ketel di atas mangkuk, mulai miring
    apply_pose(arm, 100, work_pose(head=LOOK_BOWL,
                                   armL=("at", KETTLE_POUR),
                                   armR=("at", BOWL_R)))
    key_loc(kettle, 100, (-0.24, -0.21, 0.64))
    key_rot(kettle, 100, (0, 0.5, 0))
    # f104-120: air mengalir + uap naik
    key_loc(water, 104, (-0.06, -0.19, 0.58))
    key_rot(water, 104, (0, 0.12, 0))
    key_scale(water, 104, 0.001)
    key_scale(water, 108, (1, 1, 0.3))
    key_scale(water, 120, (1, 1, 0.3))
    key_node(steam_mat, "Principled BSDF", "Alpha", 100, 0.0)
    key_node(steam_mat, "Principled BSDF", "Alpha", 116, 0.5)
    for i, s in enumerate(steam):
        key_scale(s, 96 + i * 4, 0.001)
        key_scale(s, 112 + i * 4, 1.0)
        key_loc(s, 112 + i * 4, (s.location.x, s.location.y,
                                 s.location.z + 0.08))
    # f124-131: berhenti tuang, ketel kembali
    key_scale(water, 124, (1, 1, 0.3))
    key_scale(water, 128, 0.001)
    key_loc(kettle, 124, (-0.24, -0.21, 0.64))
    key_rot(kettle, 124, (0, 0.15, 0))
    key_loc(kettle, 131, (-0.34, -0.20, 0.75))
    key_rot(kettle, 131, (0, 0.05, 0))
    # f131: lengan mengikuti gagang saat ketel kembali (jangan tertinggal)
    apply_pose(arm, 131, work_pose(head=LOOK_BOWL,
                                   armL=("at", (-0.335, -0.20, 0.85)),
                                   armR=("at", BOWL_R)))

    # --- ADEGAN 4 (132-179): uap menipis, ketel diletakkan ---------------------
    key_loc(kettle, 136, (-0.38, -0.28, 0.67))
    key_rot(kettle, 136, (0, 0, 0))
    apply_pose(arm, 136, work_pose(armL=("at", KETTLE_H),
                                   armR=("at", BOWL_R)))
    apply_pose(arm, 148, work_pose(armL=("dir", REST_L),
                                   armR=("dir", REST_R)))
    key_node(steam_mat, "Principled BSDF", "Alpha", 140, 0.35)
    key_node(steam_mat, "Principled BSDF", "Alpha", 160, 0.15)
    for s in steam:
        key_scale(s, 160, 0.6)
    apply_pose(arm, 179, work_pose(armL=("dir", REST_L),
                                   armR=("dir", REST_R)))

    # --- ADEGAN 5 (180-227): mengocok dengan chasen sampai berbusa ------------
    apply_pose(arm, 180, work_pose(armL=("dir", REST_L),
                                   armR=("at", CLOTH_PT)))
    # f188: chasen di tangan kanan
    pose_and_tools(
        arm, 188, work_pose(armL=("dir", REST_L),
                            armR=("at", CLOTH_PT)),
        [(chasen, paw_R, (0.0, 0.04, 0.02), (2.9, 0, 0.4))])
    # f196: dua tangan ke mangkuk, chasen masuk matcha (dua tangan memegang
    # gagang chasen — bukan bibir mangkuk)
    apply_pose(arm, 196, work_pose(armL=("at", CHASEN_HOLD),
                                   armR=("at", CHASEN_HOLD)))
    key_loc(chasen, 196, (0.02, -0.18, 0.72))
    key_rot(chasen, 196, (2.9, 0, 0.1))
    # bubuk -> cair (warna + kilap cakram)
    disc_bsdf.inputs["Base Color"].default_value = (
        *build_cat.srgb_to_linear("#7C9A3E"), 1.0)
    disc_bsdf.inputs["Base Color"].keyframe_insert(
        data_path='default_value', frame=190)
    disc_bsdf.inputs["Roughness"].default_value = 1.0
    disc_bsdf.inputs["Roughness"].keyframe_insert(
        data_path='default_value', frame=190)
    disc_bsdf.inputs["Base Color"].default_value = (
        *build_cat.srgb_to_linear("#86B04A"), 1.0)
    disc_bsdf.inputs["Base Color"].keyframe_insert(
        data_path='default_value', frame=212)
    disc_bsdf.inputs["Roughness"].default_value = 0.35
    disc_bsdf.inputs["Roughness"].keyframe_insert(
        data_path='default_value', frame=212)
    key_scale(st["powder_mound"], 200, 0.001)
    # f198-224: kocokan melingkar cepat (kunci tiap 2 frame = patah-patah)
    for i in range(12):
        f = 198 + i * 2
        a = i / 12.0 * 2 * math.pi
        key_loc(chasen, f, (0.02 + math.cos(a) * 0.03,
                            -0.18 + math.sin(a) * 0.03, 0.72))
        key_rot(chasen, f, (2.9 + 0.06 * math.sin(a * 2), 0,
                            0.15 * math.cos(a)))
        apply_pose(arm, f, work_pose(
            armL=("at", (0.02 + math.cos(a) * 0.03,
                         -0.18 + math.sin(a) * 0.03, 0.74)),
            armR=("at", (0.02 - math.cos(a) * 0.03,
                         -0.18 - math.sin(a) * 0.03, 0.74))))
    # busa muncul bertahap
    for i, fb in enumerate(st["foam"]):
        key_scale(fb, 196 + i * 2, 1.0)
    apply_pose(arm, 227, work_pose(armL=("at", CHASEN_HOLD),
                                   armR=("at", CHASEN_HOLD)))
    key_loc(chasen, 227, (0.02, -0.18, 0.72))

    # --- ADEGAN 6 (228-275): chasen disimpan, mangkuk diangkat -----------------
    key_loc(chasen, 232, (0.15, -0.05, 0.78))
    key_rot(chasen, 232, (2.9, 0, 0.3))
    apply_pose(arm, 232, work_pose(armL=("at", BOWL_L),
                                   armR=("at", (0.15, -0.05, 0.78))))
    # f244: chasen berdiri di wadahnya
    key_loc(chasen, 244, (0.30, -0.02, 0.69))
    key_rot(chasen, 244, (3.14, 0, 0))
    apply_pose(arm, 244, work_pose(armL=("at", BOWL_L),
                                   armR=("dir", REST_R)))
    # f252-268: mangkuk terangkat dua tangan
    apply_pose(arm, 252, work_pose(armL=("at", BOWL_L),
                                   armR=("at", BOWL_R)))
    key_loc(bowl, 252, (0.02, -0.18, 0.60))
    key_rot(bowl, 252, (0, 0, 0))
    key_loc(bowl, 260, (0.02, -0.18, 0.73))
    key_rot(bowl, 260, (-0.12, 0, 0))
    apply_pose(arm, 260, work_pose(armL=("at", BOWL_LIFT_L),
                                   armR=("at", BOWL_LIFT_R)))
    key_loc(bowl, 268, (0.02, -0.18, 0.76))
    key_rot(bowl, 268, (-0.12, 0, 0))
    for s in steam:
        key_loc(s, 268, (s.location.x, s.location.y, s.location.z + 0.16))
    apply_pose(arm, 275, work_pose(armL=("at", BOWL_LIFT_L),
                                   armR=("at", BOWL_LIFT_R)))

    # --- ADEGAN 7 (276-323): pegang mangkuk, mata terpejam puas ------------------
    for o in parts["eyes_open"]:
        key_hide(o, 276, True)
    for o in parts["eyes_closed"]:
        key_hide(o, 276, False)
    apply_pose(arm, 276, work_pose(head=LOOK_BOWL, head_roll=0.12,
                                   armL=("at", BOWL_LIFT_L),
                                   armR=("at", BOWL_LIFT_R)))
    key_node(steam_mat, "Principled BSDF", "Alpha", 276, 0.3)
    # goyang ekor + mangkuk naik-turun halus + hujan turun
    for f in range(276, 324, 8):
        t = (f - 276) / 48.0 * 2 * math.pi
        tail_dir = (0.25 + 0.12 * math.sin(t), -0.05, 0.95)
        apply_pose(arm, f, work_pose(head=LOOK_BOWL, head_roll=0.12,
                                     armL=("at", BOWL_LIFT_L),
                                     armR=("at", BOWL_LIFT_R),
                                     tail=tail_dir))
        key_loc(bowl, f, (0.02, -0.18, 0.76 + 0.005 * math.sin(t * 2)))
    for i, s in enumerate(st["sliders"]):
        z0 = s.location.z
        key_loc(s, 276, (s.location.x, s.location.y, z0))
        key_loc(s, 300, (s.location.x, s.location.y, z0 - 0.25))
        key_loc(s, 323, (s.location.x, s.location.y, z0 - 0.5))
    apply_pose(arm, 323, work_pose(head=LOOK_BOWL, head_roll=0.12,
                                   armL=("at", BOWL_LIFT_L),
                                   armR=("at", BOWL_LIFT_R)))

    # --- Semua f-curve -> CONSTANT (gerakan patah stop motion) ------------------
    # Blender 5.x: f-curve ada di strip.channelbag(slot) per action slot.
    # (Jangan dedup pakai id() — wrapper bpy bisa dibebaskan dan id dipakai
    # ulang sehingga f-curve terlewat.)
    n_fc = 0
    for action in bpy.data.actions:
        for layer in getattr(action, 'layers', []):
            for strip in layer.strips:
                for slot in getattr(action, 'slots', []):
                    try:
                        cb = strip.channelbag(slot)
                    except Exception:
                        continue
                    if cb is None:
                        continue
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points:
                            kp.interpolation = 'CONSTANT'
                        n_fc += 1
    print("[animate] %d f-curve di-set CONSTANT" % n_fc)
    print("[animate] %d frame @ %d fps = %.1f detik"
          % (TOTAL_FRAMES, FPS, TOTAL_FRAMES / FPS))


def main():
    data = build_scene()
    animate_all(data)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("[animate] tersimpan:", OUT_BLEND)


if __name__ == "__main__":
    main()
