import os
import tempfile
from yt_dlp import YoutubeDL
from core.ffmpeg.ffmpeg_manager import FFmpegManager


class VideoDownloader_Video:

    @staticmethod
    def download_video_with_audio(video_info, video_stream, audio_stream, output_path, callback=None):
        """
        Faz download separado de vídeo e áudio e combina com FFmpeg.
        """

        def report_status(msg: str, progress: int, time=None):
            if callback:
                callback(msg, progress, time)

        try:
            report_status("Checking...", 25, 0.6)

            info = video_info["yt_object"]
            url = info["webpage_url"]

            with tempfile.TemporaryDirectory() as temp_dir:

                video_opts = {
                    "format": str(video_stream["format_id"]),
                    "outtmpl": "temp_video.%(ext)s",
                    "paths": {"home": temp_dir},
                    "quiet": True,
                    "no_warnings": True,
                }

                audio_opts = {
                    "format": str(audio_stream["format_id"]),
                    "outtmpl": "temp_audio.%(ext)s",
                    "paths": {"home": temp_dir},
                    "quiet": True,
                    "no_warnings": True,
                }

                report_status("Downloading video...", 50)

                with YoutubeDL(video_opts) as ydl:
                    ydl.download([url])

                report_status("Downloading audio...", 65)

                with YoutubeDL(audio_opts) as ydl:
                    ydl.download([url])

                video_file = next(
                    (os.path.join(temp_dir, f) for f in os.listdir(temp_dir) if f.startswith("temp_video")),
                    None
                )
                audio_file = next(
                    (os.path.join(temp_dir, f) for f in os.listdir(temp_dir) if f.startswith("temp_audio")),
                    None
                )

                if not video_file or not audio_file:
                    raise FileNotFoundError("Arquivos temporários não encontrados")

                title = info.get("title", "video").strip()
                safe_title = "".join(c for c in title if c.isalnum() or c in (" ", "-", "_")).strip()
                if not safe_title:
                    safe_title = "video"

                output_file = os.path.join(output_path, f"{safe_title}.mp4")

                report_status("Merging with FFmpeg...", 80)

                FFmpegManager.merge_audio_video(
                    video_path=video_file,
                    audio_path=audio_file,
                    output_path=output_file
                )

                report_status("Finished", 100, 0.8)

                return output_file

        except Exception as e:
            raise Exception(f"VideoDownloader_Video: {e}")
