from yt_dlp import YoutubeDL

class VideoInfoExtractor:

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
