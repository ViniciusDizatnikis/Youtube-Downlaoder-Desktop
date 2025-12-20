import subprocess
from .ffmpeg_checker import is_ffmpeg_available
from .ffmpeg_path import get_ffmpeg_path
import os


class FFmpegManager:

    @staticmethod
    def ensure_ffmpeg():
        """Garante que o ffmpeg está disponível"""
        if is_ffmpeg_available():
            return True

        return False

    @staticmethod
    def merge_audio_video(video_path: str, audio_path: str, output_path: str):
        """
        Combina vídeo e áudio usando FFmpeg (seguro contra erro de encoding)
        """
        if not FFmpegManager.ensure_ffmpeg():
            raise RuntimeError("FFmpeg não está disponível")

        ffmpeg_exe = get_ffmpeg_path()
        if not ffmpeg_exe:
            ffmpeg_exe = "ffmpeg"

        cmd = [
            ffmpeg_exe,
            "-y",
            "-i", video_path,
            "-i", audio_path,
            "-c:v", "copy",
            "-c:a", "aac",
            "-shortest",
            output_path,
        ]

        try:
            result = subprocess.run(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE
            )

            if result.returncode != 0:
                error = result.stderr.decode("utf-8", errors="ignore")
                raise RuntimeError(f"Erro ao combinar vídeo e áudio:\n{error}")

        except Exception as e:
            raise RuntimeError(f"Falha no FFmpeg: {e}") from e


    @staticmethod
    def convert_audio(input_file, output_file, cover_image=None, bitrate="192k"):
        """
        Converte qualquer áudio para MP3 e opcionalmente adiciona capa.
        
        Parâmetros:
        - input_file: caminho do áudio original (.m4a, .webm, etc)
        - output_file: caminho do arquivo final (.mp3)
        - cover_image: caminho da imagem para embutir como capa (opcional)
        - bitrate: taxa de bits do MP3 (ex: "192k", "128k", "320k")
        """
        ffmpeg_exe = get_ffmpeg_path()
        if not os.path.exists(ffmpeg_exe):
            ffmpeg_exe = "ffmpeg"  

        cmd = [ffmpeg_exe, '-y', '-i', input_file]

        if cover_image:
            cmd += [
                '-i', cover_image,
                '-map', '0:a',     
                '-map', '1:v',   
                '-c:a', 'libmp3lame',
                '-b:a', bitrate,
                '-c:v', 'mjpeg',
                '-id3v2_version', '3'
            ]
        else:
            cmd += ['-c:a', 'libmp3lame', '-b:a', bitrate]

        cmd += [output_file]

        # Executa o comando ffmpeg
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        if not os.path.exists(output_file):
            raise FileNotFoundError(f"Não foi possível criar o arquivo {output_file}")

        return output_file
    
    @staticmethod
    def get_ffmpeg_path():
        """Retorna o caminho do executável do ffmpeg"""
        return get_ffmpeg_path()
