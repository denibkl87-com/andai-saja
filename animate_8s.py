# animate_8s.py
# Tes stop-motion 8 detik: kucing felt oranye membuat teh panas.
# 96 frame @ 12 fps, semua interpolasi CONSTANT (stepped).
# Beat: siap -> angkat ketel -> tuang air panas + uap -> kocok chasen
# dengan satu cakar -> sajikan mangkuk. Semua alat sudah di meja sejak
# frame 0; tidak ada tangan manusia dan tidak ada prop teleport.
# Jalankan: blender -b --python animate_8s.py

import bpy
import math
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
if BASE not in sys.path:
    sys.path.insert(0, BASE)

import animate
import build_cat

animate.TOTAL_FRAMES = 96
OUT_BLEND = os.path.join(BASE, "kucing-matcha-8detik.blend")

HEAD_BOWL = animate.LOOK_BOWL
HEAD_KETTLE = (-0.12, -0.28, 0.92)
HEAD_FWD = (0.0, -0.36, 0.96)
BOWL_L = (-0.25, -0.18, 0.61)
BOWL_R = (0.10, -0.08, 0.59)


def set_constant_curves():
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
    print("[animate_8s] %d f-curve di-set CONSTANT" % n_fc)


def animate_8s(data):
    arm = data["cat"]["armature"]
    parts = data["cat"]["parts"]
    st = data["set"]
    bowl = st["bowl"]
    chashaku = st["chashaku"]
    chasen = st["chasen"]
    kettle = st["kettle"]
    water = st["water"]
    steam = st["steam"]
    steam_mat = st["steam_mat"]
    disc_bsdf = data["disc_mat"].node_tree.nodes["Principled BSDF"]
    steam_base = [(s.location.x, s.location.y, s.location.z) for s in steam]

    def pose(frame, arm_l, arm_r, head=HEAD_BOWL, spine=animate.LEAN,
             head_roll=0.0):
        tail = (0.42 + 0.05 * math.sin(frame / 9.0), -0.08, 0.86)
        animate.apply_pose(
            arm, frame,
            animate.work_pose(head=head, armL=("at", arm_l),
                              armR=("at", arm_r), spine=spine,
                              tail=tail, head_roll=head_roll))

    def kettle_key(frame, loc, rot_y):
        animate.key_loc(kettle, frame, loc)
        animate.key_rot(kettle, frame, (0, rot_y, 0))

    def chasen_key(frame, loc, rot):
        animate.key_loc(chasen, frame, loc)
        animate.key_rot(chasen, frame, rot)

    def steam_key(frame, scale, alpha, rise=0.0, y_shift=0.0):
        animate.key_node(steam_mat, "Principled BSDF", "Alpha", frame, alpha)
        for s, (sx, sy, sz) in zip(steam, steam_base):
            animate.key_scale(s, frame, scale)
            animate.key_loc(s, frame, (sx, sy + y_shift, sz + rise * 0.4))

    # --- Keadaan awal: bubuk sudah di mangkuk, semua alat terlihat ----------
    pose(0, (-0.34, -0.25, 0.72), BOWL_R)
    kettle_key(0, (-0.42, -0.30, 0.67), 0.0)
    chasen_key(0, (0.28, -0.16, 0.585), (1.57, 0, 0.5))
    animate.key_loc(chashaku, 0, (0.24, -0.32, 0.565))
    animate.key_rot(chashaku, 0, (1.57, 0, 0.5))
    animate.key_scale(st["chashaku_powder"], 0, 0.2)
    animate.key_loc(bowl, 0, (-0.10, -0.18, 0.60))
    animate.key_rot(bowl, 0, (0, 0, 0))
    animate.key_scale(st["powder_mound"], 0, 0.85)
    animate.key_scale(st["powder_stream"], 0, 0.001)
    animate.key_loc(water, 0, (-0.19, -0.15, 0.65))
    animate.key_rot(water, 0, (0, 0.08, 0))
    animate.key_scale(water, 0, (1, 1, 0.001))
    steam_key(0, 0.001, 0.0)
    for fb in st["foam"]:
        animate.key_scale(fb, 0, 0.001)
    for o in parts["eyes_closed"]:
        animate.key_hide(o, 0, True)
    for o in parts["eyes_open"]:
        animate.key_hide(o, 0, False)
    disc_bsdf.inputs["Base Color"].default_value = (
        *build_cat.srgb_to_linear("#7C9A3E"), 1.0)
    disc_bsdf.inputs["Base Color"].keyframe_insert(
        data_path='default_value', frame=0)
    disc_bsdf.inputs["Roughness"].default_value = 1.0
    disc_bsdf.inputs["Roughness"].keyframe_insert(
        data_path='default_value', frame=0)

    # --- 0-23: meraih, mengangkat, memosisikan ketel -------------------------
    pose(6, (-0.42, -0.30, 0.80), BOWL_R, head=HEAD_KETTLE)
    kettle_key(6, (-0.42, -0.30, 0.67), 0.0)
    pose(12, (-0.40, -0.29, 0.87), BOWL_R, head=HEAD_KETTLE)
    kettle_key(12, (-0.40, -0.29, 0.72), 0.04)
    pose(18, (-0.32, -0.26, 0.88), BOWL_R, head=HEAD_BOWL)
    kettle_key(18, (-0.38, -0.27, 0.74), 0.20)

    # --- 24-47: menuang air panas, uap naik, ketel kembali -------------------
    pose(24, (-0.30, -0.24, 0.82), BOWL_R)
    kettle_key(24, (-0.37, -0.24, 0.72), 0.42)
    animate.key_scale(water, 24, (1, 1, 0.001))
    steam_key(24, 0.001, 0.0)

    pose(28, (-0.31, -0.23, 0.77), BOWL_R)
    kettle_key(28, (-0.38, -0.23, 0.72), 0.72)
    animate.key_scale(water, 28, (1, 1, 0.30))
    steam_key(28, 0.45, 0.14, rise=0.03)

    pose(36, (-0.31, -0.23, 0.77), BOWL_R)
    kettle_key(36, (-0.38, -0.23, 0.72), 0.72)
    animate.key_scale(water, 36, (1, 1, 0.30))
    steam_key(36, 0.62, 0.18, rise=0.07)

    pose(42, (-0.32, -0.25, 0.84), BOWL_R)
    kettle_key(42, (-0.39, -0.26, 0.72), 0.25)
    animate.key_scale(water, 42, (1, 1, 0.001))
    steam_key(42, 0.65, 0.19, rise=0.09)

    pose(48, (-0.42, -0.30, 0.80), BOWL_R, head=HEAD_KETTLE)
    kettle_key(48, (-0.42, -0.30, 0.67), 0.0)
    steam_key(48, 0.60, 0.16, rise=0.10)

    # --- 49-59: cakar kiri menahan mangkuk, cakar kanan mengambil chasen -----
    pose(54, BOWL_L, (0.28, -0.16, 0.64))
    chasen_key(54, (0.28, -0.16, 0.60), (2.35, 0, 0.35))
    pose(58, (-0.115, -0.18, 0.72), (0.01, -0.17, 0.76))
    chasen_key(58, (-0.06, -0.18, 0.72), (2.95, 0, 0.10))

    # --- 60-79: mengocok satu cakar; cakar lain jelas menahan mangkuk --------
    # Telapak digeser ke samping gagang agar chasen terbaca di cakar,
    # bukan menempel/masuk ke mulut.
    for i in range(10):
        f = 60 + i * 2
        a = i / 10.0 * 2 * math.pi
        cx = -0.10 + math.cos(a) * 0.025
        cy = -0.18 + math.sin(a) * 0.025
        chasen_key(f, (cx, cy, 0.70),
                   (2.95 + 0.05 * math.sin(a * 2), 0,
                    0.12 * math.cos(a)))
        pose(f, (cx - 0.015, cy, 0.72), BOWL_R)
    pose(79, (-0.115, -0.18, 0.72), BOWL_R)
    chasen_key(79, (-0.10, -0.18, 0.70), (2.95, 0, 0.10))
    steam_key(64, 0.55, 0.14, rise=0.11)
    steam_key(79, 0.58, 0.15, rise=0.13)

    disc_bsdf.inputs["Base Color"].default_value = (
        *build_cat.srgb_to_linear("#7C9A3E"), 1.0)
    disc_bsdf.inputs["Base Color"].keyframe_insert(
        data_path='default_value', frame=58)
    disc_bsdf.inputs["Base Color"].default_value = (
        *build_cat.srgb_to_linear("#86B04A"), 1.0)
    disc_bsdf.inputs["Base Color"].keyframe_insert(
        data_path='default_value', frame=76)
    disc_bsdf.inputs["Roughness"].default_value = 1.0
    disc_bsdf.inputs["Roughness"].keyframe_insert(
        data_path='default_value', frame=58)
    disc_bsdf.inputs["Roughness"].default_value = 0.35
    disc_bsdf.inputs["Roughness"].keyframe_insert(
        data_path='default_value', frame=76)
    animate.key_scale(st["powder_mound"], 64, 0.55)
    animate.key_scale(st["powder_mound"], 76, 0.001)
    for i, fb in enumerate(st["foam"]):
        animate.key_scale(fb, 62 + i, 1.0)

    # --- 80-95: simpan chasen, angkat dan sajikan mangkuk --------------------
    pose(82, BOWL_L, (0.30, -0.02, 0.72))
    chasen_key(82, (0.30, -0.02, 0.69), (3.14, 0, 0))
    pose(85, BOWL_L, BOWL_R)
    animate.key_loc(bowl, 85, (-0.10, -0.18, 0.60))
    animate.key_rot(bowl, 85, (0, 0, 0))

    pose(89, (-0.24, -0.14, 0.70), (0.04, -0.14, 0.70),
         head=HEAD_FWD, spine=(0.0, 0.10, 0.99))
    animate.key_loc(bowl, 89, (-0.10, -0.14, 0.68))
    animate.key_rot(bowl, 89, (-0.08, 0, 0))
    steam_key(89, 0.68, 0.17, rise=0.17, y_shift=0.04)

    pose(92, (-0.24, -0.12, 0.72), (0.04, -0.12, 0.72),
         head=HEAD_FWD, spine=(0.0, 0.08, 0.99), head_roll=0.08)
    animate.key_loc(bowl, 92, (-0.10, -0.12, 0.70))
    animate.key_rot(bowl, 92, (-0.08, 0, 0))
    for o in parts["eyes_open"]:
        animate.key_hide(o, 92, True)
    for o in parts["eyes_closed"]:
        animate.key_hide(o, 92, False)

    pose(95, (-0.24, -0.12, 0.72), (0.04, -0.12, 0.72),
         head=HEAD_FWD, spine=(0.0, 0.08, 0.99), head_roll=0.08)
    animate.key_loc(bowl, 95, (-0.10, -0.12, 0.70))
    animate.key_rot(bowl, 95, (-0.08, 0, 0))
    steam_key(95, 0.72, 0.16, rise=0.20, y_shift=0.06)

    set_constant_curves()
    print("[animate_8s] 96 frame @ 12 fps = 8.0 detik")


def build_and_animate():
    data = animate.build_scene()
    animate_8s(data)
    return data


def main():
    build_and_animate()
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("[animate_8s] tersimpan:", OUT_BLEND)


if __name__ == "__main__":
    main()
