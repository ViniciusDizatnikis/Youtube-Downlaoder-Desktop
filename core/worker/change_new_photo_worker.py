from PyQt5.QtCore import QThread, pyqtSignal
from core.user import User
from core.utils import ImageProcessor
import time


class ChangeNewPhotoWorker(QThread):
    """
    Worker thread responsável por processar a mudança de foto
    sem travar a UI.
    """

    # Sinais
    progress_updated = pyqtSignal(int, str)   # progresso, mensagem
    finished = pyqtSignal(object)             # QPixmap ou None
    error_occurred = pyqtSignal(str)          # mensagem de erro

    def __init__(self, file_path, width, height, url=None):
        super().__init__()
        self.file_path = file_path
        self.width = width
        self.height = height
        self.url_img = url
        self.user = User()

    def status_message(self, message: str, progress: int, delay: float = None) -> None:
        """Emite atualização de status opcionalmente com atraso."""
        self.progress_updated.emit(progress, message)
        if delay:
            time.sleep(delay)

    def run(self) -> None:
        """Executa o processamento da foto em uma thread separada."""
        try:
            is_download = bool(self.url_img)

            # Download da foto
            if is_download:
                self.status_message("Downloading photo...", 20, 0.9)
                self.file_path = ImageProcessor.download_profile_photo(
                    self.url_img,
                    self.user._get_photo_user_downloads()
                )

                if not self.file_path:
                    self.error_occurred.emit("Failed to download photo")
                    return

            # Redimensionamento
            self.status_message("Resizing photo...", 40, 0.5)
            result_pixmap = self.user.save_and_update_user_photo(
                self.file_path,
                is_download=is_download
            )

            if not result_pixmap or result_pixmap.isNull():
                self.error_occurred.emit("Failed to process photo")
                return

            # Finalização
            self.status_message("Finishing", 80, 0.5)
            self.status_message("Photo updated successfully", 100)

            # Emite sinal de conclusão
            self.finished.emit(result_pixmap)

        except Exception as e:
            self.error_occurred.emit(f"Error processing photo: {str(e)}")
