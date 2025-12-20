from PyQt5.QtCore import QThread, pyqtSignal
from core.yt_dlp.VideoDownloader_Video import VideoDownloader_Video
from core.yt_dlp.VideoDownloader_Audio import VideoDownloader_Audio
import time
import os


class YtDlpDownloadWorker(QThread):

    # Sinais
    progress_updated = pyqtSignal(int) # progresso da barra de download
    status_updated = pyqtSignal(str) # texto do carregamento
    finished = pyqtSignal(str) # caminho do arquivo baixado
    error_occurred = pyqtSignal(str) # mensagem de erro

    def __init__(self, video_info, download_type,stream=None, video_stream=None, audio_stream=None, user=None):
        
        super().__init__()
        # info video
        self.video_info = video_info
        self.download_type = download_type  
        self.stream = stream
        self.video_stream = video_stream
        self.audio_stream = audio_stream

        # do user
        self.user = user
        
        directory_path = self.user.get_directory_pendrive()
        if not directory_path or not os.path.exists(directory_path):
            directory_path = self.user.get_download_directory()
        
        self.output_path = directory_path


    def status_callback(self, msg: str, progress: int, delay: float = None):
        """Callback para atualizar o status e progresso do download."""
        self.status_updated.emit(str(msg))
        if isinstance(progress, int):
            self.progress_updated.emit(progress)
        if delay:
            time.sleep(delay)



    def run(self):
        """Executa o download"""
        try:
            
            self.status_callback("Booting", 1, 0.8)

            if self.download_type == "audio":
                convert = self.stream.get("convert_to", "") == "mp3"
                
                self.status_callback("Getting information from Audio...", 20, 0.8)

                file_path = VideoDownloader_Audio.download_audio(
                    self.video_info,
                    self.stream,
                    self.output_path,
                    convert_to_mp3=convert,
                    callback=self.status_callback,    
                )

            elif self.download_type == "video_with_audio":
                
                self.status_callback("Getting information from Video...", 20, 0.8)

                file_path = VideoDownloader_Video.download_video_with_audio(
                    self.video_info,
                    self.video_stream,
                    self.audio_stream,
                    self.output_path,
                    callback=self.status_callback   
                )

            else:
                raise ValueError(f"Tipo de download inválido: {self.download_type}")

            self.finished.emit(file_path)
        except Exception as e:
            self.error_occurred.emit(str(e))

