"""
Worker thread para busca de informações de vídeo em segundo plano
"""

import re
from PyQt5.QtCore import QThread, pyqtSignal

from core.yt_dlp.VideoInfoExtractor import VideoInfoExtractor
from core.yt_dlp.VideoStreamExtractor import VideoStreamExtractor




class VideoSearchWorker(QThread):
    """
    Worker thread para buscar informações de vídeo sem travar a UI
    """

    # ======== SINAIS ========
    progress_updated = pyqtSignal(str)
    progress_value = pyqtSignal(int)
    finished = pyqtSignal(dict, dict) 
    error_occurred = pyqtSignal(str)
    url_warning = pyqtSignal(str)

    def __init__(self, url: str, type_: str = "video"):
        super().__init__()
        self.url = url
        self.type_ = type_
        self._cancelled = False

    def run(self):
        """Executa busca em segundo plano"""

        try:
            # ==========================
            # Normaliza URL (remove playlist)
            # ==========================
            if self.type_ == "video":
                self._sanitize_youtube_url()

            if self._cancelled:
                return

            self.progress_updated.emit("Buscando informações do vídeo...")
            self.progress_value.emit(20)

            # ==========================
            # Busca informações
            # ==========================
            info = VideoInfoExtractor.get_video_info(self.url)
            

            if not info:
                self.error_occurred.emit("URL inválida ou vídeo não encontrado")
                return

            if self._cancelled:
                return

            self.progress_updated.emit("Extraindo streams disponíveis...")
            self.progress_value.emit(60)

            # ==========================
            # Extrai streams
            # ==========================
            streams = VideoStreamExtractor.get_all_streams(info)

            if self._cancelled:
                return

            # ==========================
            # Finaliza
            # ==========================
            self.progress_value.emit(100)
            self.finished.emit(info, streams)

        except Exception as e:
            self.error_occurred.emit(f"Erro na busca: {str(e)}")

    # ==================================================
    # AUXILIARES
    # ==================================================
    def _sanitize_youtube_url(self):
        """Remove playlist da URL do YouTube"""
        if "youtube.com" not in self.url:
            return

        match = re.search(r'watch\?v=([\w-]+)', self.url)

        if not match:
            self.url_warning.emit("YouTube URL not found in pasted text.")
            raise Exception("Invalid YouTube URL")

        video_id = match.group(1)
        self.url = f"https://www.youtube.com/watch?v={video_id}"

    def cancel(self):
        """Cancela a operação"""
        self._cancelled = True
