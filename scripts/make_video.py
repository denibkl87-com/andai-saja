"""Gabungkan PNG sequence (frame_0001.png, ...) menjadi MP4 30 fps.

Dipakai dari CLI:
    python3 scripts/make_video.py <folder_frame> <file_mp4> [fps]
"""

import subprocess
import sys
import os


def main():
    frames_dir = sys.argv[1]
    out = sys.argv[2]
    fps = sys.argv[3] if len(sys.argv) > 3 else "30"
    pattern = os.path.join(frames_dir, "frame_%04d.png")
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-framerate", fps,
            "-i", pattern,
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-r", fps,
            out,
        ],
        check=True,
    )
    print(f"Video jadi: {out}")


if __name__ == "__main__":
    main()
