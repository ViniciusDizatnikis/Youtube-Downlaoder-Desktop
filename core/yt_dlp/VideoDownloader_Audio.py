import os
import traceback
from yt_dlp import YoutubeDL
from core.ffmpeg.ffmpeg_manager import FFmpegManager

class VideoDownloader_Audio:

    @staticmethod
    def download_audio(
        video_info, 
        stream, 
        output_path, 
        convert_to_mp3=False, 
        cover_image=None, 
        callback=None,
    ):
        """
        Faz download de um stream individual (áudio OU vídeo).
        Se convert_to_mp3=True, usa FFmpegManager para converter antes de salvar.
        Callback pode ser usado para transmitir status/progresso.
        """

        def report_status(msg: str, progress: int, time = None):
            if callback:
                callback(msg, progress, time)

        try:    
            report_status("Cheking...", 25, 0.6)

            if not video_info or not stream:
                raise ValueError("Informações de vídeo ou stream não fornecidas")

            format_id = stream.get('itag') or stream.get('format_id')

            if not format_id:
                raise ValueError("ID do formato não encontrado")

            info = video_info["yt_object"]

            title = info.get('title', 'unknown')

            
            report_status("Normalizing Title", 35, 0.5)


            # Normaliza o título
            safe_title = "".join(c for c in title if c.isalnum() or c in " _-")

            report_status("Booting ffmpeg", 40, 0.8)

            # Caminho do ffmpeg
            ffmpeg_path = FFmpegManager.get_ffmpeg_path()

            if not os.path.exists(ffmpeg_path):
                ffmpeg_path = "ffmpeg" 

            # Hook de progresso do yt-dlp
            def progress_hook(d):
                if d['status'] == 'downloading':
                    percent = d.get('_percent_str', '').strip()
                    speed = d.get('_speed_str', '')
                    eta = d.get('_eta_str', '')
                    report_status("downloading", {
                        "percent": percent,
                        "speed": speed,
                        "eta": eta
                    })
                elif d['status'] == 'finished':
                    report_status("download_finished", {"filename": d.get('filename')})

            # Opções do yt-dlp
            ydl_opts = {
                'format': str(format_id),
                'outtmpl': os.path.join(output_path, f"{safe_title}.%(ext)s"),
                'quiet': True,
                'no_warnings': True,
                'ffmpeg_location': ffmpeg_path,
                'progress_hooks': [progress_hook]
            }

            report_status("Starting Download...", 50)

            # Download do arquivo bruto
            with YoutubeDL(ydl_opts) as ydl:
                info_dict = ydl.extract_info(info['webpage_url'], download=True)
                raw_path = ydl.prepare_filename(info_dict)

            if not os.path.exists(raw_path):
                raise FileNotFoundError("Arquivo baixado não encontrado")

            # Se pedir MP3, converte antes de salvar usando FFmpegManager
            if convert_to_mp3:  
                report_status("Converting To MP3", 90)

                mp3_path = os.path.join(output_path, f"{safe_title}.mp3")
                report_status("converting_to_mp3", {"source": raw_path, "target": mp3_path})
                FFmpegManager.convert_audio(raw_path, mp3_path, cover_image=cover_image)
                os.remove(raw_path)
                return mp3_path

            report_status("Finished", 100 , 0.8)

            return raw_path

        except Exception as e:
            report_status("error", {"error": str(e)})
            print(f"Erro no download audio: {e}")
            traceback.print_exc()
            
            raise Exception(f"Erro no download audio: {str(e)}")