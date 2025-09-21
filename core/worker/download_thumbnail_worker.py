from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtGui import QPixmap
from core.media_maker.yt_dlp_downloader import YtDlpDownloader


class DownloadThumbnailWorker(QThread):
    """
    Worker thread para processar mudança de foto sem travar a UI
    """
    # Sinais
    progress_updated = pyqtSignal(int, str)     # progresso (% , status)
    finished = pyqtSignal(QPixmap)              # retorna QPixmap pronto
    error_occurred = pyqtSignal(str)            # erros

    def __init__(self, url):
        super().__init__()
        self.url = url
        self.yt_dlp = YtDlpDownloader()
        self._cancelled = False


    def run(self):
        try:
            if self._cancelled:
                return

            self.progress_updated.emit(0, "Baixando thumbnail...")

            result_pixmap = self.yt_dlp.download_thumbnail(url=self.url)

            if self._cancelled:
                return

            if not result_pixmap or result_pixmap.isNull():
                self.error_occurred.emit("Falha ao processar a foto")
                return

            self.progress_updated.emit(100, "Thumbnail concluída")
            self.finished.emit(result_pixmap)

        except Exception as e:
            self.error_occurred.emit(f"Erro ao processar foto: {str(e)}")
        
        def cancel(self):
            """Cancela a operação em andamento"""
            self._cancelled = True

