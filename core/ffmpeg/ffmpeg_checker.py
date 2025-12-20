import os
import subprocess
from .ffmpeg_path import get_ffmpeg_path


def is_ffmpeg_available():
    ffmpeg_path = get_ffmpeg_path()

    if os.path.exists(ffmpeg_path):
        try:
            subprocess.run(
                [ffmpeg_path, "-version"],
                capture_output=True,
                check=True,
                text=True
            )
            return True
        except Exception:
            pass

    try:
        subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            check=True,
            text=True
        )
        return True
    except Exception:
        return False
