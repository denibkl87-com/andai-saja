import bpy
import sys
import os

"""Render satu rentang frame dari file .blend, headless.

Dipakai dari CLI:
    blender -b <file.blend> --python scripts/render_range.py -- \
        <file.blend> <frame_awal> <frame_akhir> <folder_output> [engine]

Pengaturan dipaksa di sini supaya hasil sama di mesin mana pun:
resolusi 720x1280 (9:16), 30 fps, output PNG berurutan (frame_0001.png).
"""


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    blend = argv[0]
    start = int(argv[1])
    end = int(argv[2])
    outdir = argv[3]
    engine = argv[4] if len(argv) > 4 else "BLENDER_EEVEE"

    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene

    scene.render.resolution_x = 720
    scene.render.resolution_y = 1280
    # RENDER_PCT=50 untuk test render (resolusi setengah) — default 100.
    scene.render.resolution_percentage = int(os.environ.get("RENDER_PCT", "100"))
    scene.render.fps = 30
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(outdir, "frame_")
    # Jangan render melewati frame akhir adegan (hindari frame kosong/statis).
    end = min(end, scene.frame_end)
    scene.frame_start = start
    scene.frame_end = end

    # Blender 5.x memakai BLENDER_EEVEE, 4.2 memakai BLENDER_EEVEE_NEXT.
    # Terima keduanya, jatuhkan ke yang tersedia.
    try:
        scene.render.engine = engine
    except Exception:
        scene.render.engine = (
            "BLENDER_EEVEE" if engine != "BLENDER_EEVEE" else "BLENDER_EEVEE_NEXT"
        )

    print(f"Render {blend} frame {start}-{end} engine={scene.render.engine}")
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
