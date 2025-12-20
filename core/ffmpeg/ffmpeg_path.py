import sys
import platform
from pathlib import Path


def get_ffmpeg_dir():
    """
    Retorna a pasta onde este arquivo está localizado
    (compatível com PyInstaller)
    """
    if getattr(sys, 'frozen', False):

        return Path(sys._MEIPASS) / "core" / "ffmpeg"
    

    return Path(__file__).parent


def get_ffmpeg_path():
    """
    Retorna o caminho do executável ffmpeg,
    verificando primeiro na pasta local
    """
    system = platform.system().lower()
    ffmpeg_dir = get_ffmpeg_dir()

    if system == "windows":
        ffmpeg_path = ffmpeg_dir / "ffmpeg.exe"
    else:
        ffmpeg_path = ffmpeg_dir / "ffmpeg"

    if ffmpeg_path.exists():
        return str(ffmpeg_path)

    return "ffmpeg"
