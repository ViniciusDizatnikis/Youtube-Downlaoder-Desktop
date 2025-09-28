import os
import json
import tempfile
import subprocess
import requests
from PyQt5.QtGui import QPixmap
from yt_dlp import YoutubeDL
from core.media_maker.ffmpeg_manager import FFmpegManager
from yt_dlp import YoutubeDL
import traceback

class YtDlpDownloader:
    """
    Classe utilitária para download e extração de informações de vídeos usando yt-dlp.
    """

    # ============================
    # INFO
    # ============================

    @staticmethod
    def get_video_info(url):
        """
        Extrai informações do vídeo usando yt-dlp.
        """
        
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': False,
                'noplaylist': True,
                'socket_timeout': 30,
                'retries': 3
            }

            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)

                return {
                    "title": info.get('title', 'N/A'),
                    "author": info.get('uploader', 'N/A'),
                    "length": info.get('duration', 0),
                    "views": info.get('view_count', 0),
                    "thumbnail_url": info.get('thumbnail', ''),
                    "description": info.get('description', ''),
                    "yt_object": info
                }

        except Exception as e:
            print(f"Erro ao extrair informações do vídeo: {e}")
            return None

    # ============================
    # STREAMS
    # ============================

    @staticmethod
    def get_all_streams(video_info):
        """
        Extrai todos os streams de áudio e vídeo disponíveis.
        """
        try:
            if not video_info or not video_info.get("yt_object"):
                return {"video_only": [], "audio_only": []}

            info = video_info["yt_object"]
            formats = info.get('formats', [])

            streams_dict = {"video_only": [], "audio_only": []}

            for fmt in formats:
                filesize = fmt.get('filesize')
                # Pula se o tamanho for None ou menor ou igual a zero.
                if not isinstance(filesize, int) or filesize <= 0:
                    continue
                
                lang = fmt.get('language')
                acodec = fmt.get('acodec', 'none')
                vcodec = fmt.get('vcodec', 'none')

                if acodec == 'none' and vcodec == 'none':
                    continue

                if acodec != 'none' and vcodec == 'none':
                    stream_data = YtDlpDownloader._extract_audio_data(fmt)
                    stream_mp3 = YtDlpDownloader._extract_audio_data(fmt, "mp3")
                    if stream_data and stream_mp3:
                        streams_dict["audio_only"].append(stream_data)
                        streams_dict["audio_only"].append(stream_mp3)


                elif vcodec != 'none' and acodec == 'none':
                    stream_data = YtDlpDownloader._extract_video_data(fmt)
                    if stream_data:
                        streams_dict["video_only"].append(stream_data)

                elif acodec != 'none' and vcodec != 'none':
                    audio_data = YtDlpDownloader._extract_audio_data(fmt)
                    if audio_data:
                        audio_data["is_combined"] = True
                        streams_dict["audio_only"].append(audio_data)

                    video_data = YtDlpDownloader._extract_video_data(fmt)
                    if video_data:
                        video_data["is_combined"] = True
                        streams_dict["video_only"].append(video_data)

            # 🔧 filtro de áudio: prioridade pt-BR
            if streams_dict["audio_only"]:
                ptbr_audio = [s for s in streams_dict["audio_only"] if s.get("language") == "pt-BR"]

                if ptbr_audio:
                    streams_dict["audio_only"] = ptbr_audio

            # ordena áudio e vídeo
            streams_dict["audio_only"].sort(key=YtDlpDownloader._audio_sort_key)
            streams_dict["video_only"].sort(key=YtDlpDownloader._video_sort_key)

            return streams_dict

        except Exception as e:
            print(f"Erro ao extrair streams: {e}")
            return {"video_only": [], "audio_only": []}

    @staticmethod
    def _extract_audio_data(fmt, type_audio=None):
        """ Extrai informações de um stream de áudio """
        try:
            if type_audio:
                return {
                "format_id": fmt.get('format_id'),
                "itag": fmt.get('format_id'),
                "mime_type": "mp3",
                "type": "audio_only",
                "abr": f"{int(fmt.get('abr', 0))}kbps" if fmt.get('abr') else None,
                "filesize": fmt.get('filesize') or fmt.get('filesize_approx', 0),
                "ext": '',
                "language": fmt.get('language', ''),
                "acodec": fmt.get('acodec'),
                "convert_to": type_audio,
                "url": fmt.get('url', '')
            }
            else:
                return {
                    "format_id": fmt.get('format_id'),
                    "itag": fmt.get('format_id'),
                    "mime_type": f"audio/{fmt.get('ext', 'unknown')}",
                    "type": "audio_only",
                    "abr": f"{int(fmt.get('abr', 0))}kbps" if fmt.get('abr') else None,
                    "filesize": fmt.get('filesize') or fmt.get('filesize_approx', 0),
                    "ext": fmt.get('ext'),
                    "language": fmt.get('language', ''),
                    "acodec": fmt.get('acodec'),
                    "convert_to": "",
                    "url": fmt.get('url', '')
                }
        except Exception as e:
            print(f"Erro ao extrair dados de áudio: {e}")
            return None

    @staticmethod
    def _extract_video_data(fmt):
        """ Extrai informações de um stream de vídeo """
        try:
            return {
                "format_id": fmt.get('format_id'),
                "itag": fmt.get('format_id'),
                "mime_type": f"video/{fmt.get('ext', 'unknown')}",
                "type": "video_only",
                "res": f"{fmt.get('height', 0)}p" if fmt.get('height') else None,
                "fps": fmt.get('fps'),
                "filesize": fmt.get('filesize') or fmt.get('filesize_approx', 0),
                "ext": fmt.get('ext'),
                "vcodec": fmt.get('vcodec'),
                "url": fmt.get('url', '')
            }
        except Exception as e:
            print(f"Erro ao extrair dados de vídeo: {e}")
            return None

    @staticmethod
    def _audio_sort_key(stream):
        # prioridade: MP3 = 0, outros = 1
        type_audio = stream.get('convert_to', '').lower()
        priority = 0 if type_audio == 'mp3' else 1

        abr = 0.0
        if stream.get('abr'):
            try:
                abr = int(str(stream['abr']).replace('kbps', ''))
            except:
                abr = 0.0

        return (priority, -abr)

    @staticmethod
    def _video_sort_key(stream):
        """ Ordena streams de vídeo (prioridade: MP4 > outros, maior resolução primeiro) """
        ext = stream.get('ext', '').lower()
        height = stream.get('res', '0p')
        try:
            height_num = int(height.replace('p', ''))
        except:
            height_num = 0

        ext_priority = 0 if ext == 'mp4' else 1
        return (ext_priority, -height_num)

    # ============================
    # DOWNLOAD
    # ============================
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

    @staticmethod
    def download_video_with_audio(video_info, video_stream, audio_stream, output_path, callback=None):
        """
        Faz download separado de vídeo e áudio e combina com FFmpeg.
        """

        def report_status(msg: str, progress: int, time = None):
            if callback:
                callback(msg, progress, time)

        try:
            report_status("Cheking...", 25, 0.6)

            with tempfile.TemporaryDirectory() as temp_dir:
                video_opts = {
                    'format': str(video_stream.get('format_id')),
                    'outtmpl': os.path.join(temp_dir, 'temp_video.%(ext)s'),
                    'quiet': True,
                }

                audio_opts = {
                    'format': str(audio_stream.get('format_id')),
                    'outtmpl': os.path.join(temp_dir, 'temp_audio.%(ext)s'),
                    'quiet': True,
                }

                report_status("Downloading Video...", 50)

                info = video_info["yt_object"]
                url = info['webpage_url']

                with YoutubeDL(video_opts) as ydl:
                    ydl.download([url])

                report_status("Downloading Audio...", 60)

                with YoutubeDL(audio_opts) as ydl:
                    ydl.download([url])

                video_file = next((os.path.join(temp_dir, f) for f in os.listdir(temp_dir) if f.startswith('temp_video')), None)
                audio_file = next((os.path.join(temp_dir, f) for f in os.listdir(temp_dir) if f.startswith('temp_audio')), None)

                if not video_file or not audio_file:
                    raise FileNotFoundError("Arquivos de vídeo/áudio não encontrados")


                title = info.get('title', 'video')
                safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).strip()
                output_file = os.path.join(output_path, f"{safe_title}.mp4")

                report_status("Merging with FFmpeg...", 75)

                YtDlpDownloader._merge_with_ffmpeg(video_file, audio_file, output_file)

                report_status("Finished", 100, 0.8)

                return output_file

        except Exception as e:
            raise Exception(f"Erro no download combinado: {str(e)}")

    @staticmethod
    def _merge_with_ffmpeg(video_path, audio_path, output_path):
        """
        Usa FFmpeg para combinar vídeo e áudio.
        """
        try:
            if not FFmpegManager.is_ffmpeg_available():
                if not FFmpegManager.download_ffmpeg():
                    raise Exception("FFmpeg não disponível")

            ffmpeg_path = FFmpegManager.get_ffmpeg_path()

            cmd = [
                ffmpeg_path,
                '-i', video_path,
                '-i', audio_path,
                '-c:v', 'copy',
                '-c:a', 'aac',
                '-shortest',
                '-y',
                output_path
            ]

            result = subprocess.run(cmd, capture_output=True, text=True)

            if result.returncode != 0:
                raise Exception(f"FFmpeg falhou: {result.stderr}")


        except Exception as e:
            raise Exception(f"Erro ao combinar arquivos: {str(e)}")

    # ============================
    # THUMBNAIL
    # ============================

    @staticmethod
    def download_thumbnail(url):
        """
        Baixa a thumbnail de um vídeo e retorna como QPixmap.
        """
        try:
            response = requests.get(url, timeout=10)

            if response.status_code == 200:
                pixmap = QPixmap()
                pixmap.loadFromData(response.content)
                return pixmap
            return None
        except Exception as e:
            print(f"Erro ao baixar thumbnail: {e}")
            return None

# ============================
# FUNÇÕES DE COMPATIBILIDADE
# ============================

def get_video_info(url):
    return YtDlpDownloader.get_video_info(url)

def get_all_streams_json_from_yt(video_info):
    return YtDlpDownloader.get_all_streams(video_info)

def download_thumbnail(url):
    return YtDlpDownloader.download_thumbnail(url)
