"""
Worker thread para busca de informações de vídeo em segundo plano
"""

from PyQt5.QtCore import QThread, pyqtSignal
from core.media_maker.yt_dlp_downloader import get_video_info, get_all_streams_json_from_yt
import re


class VideoSearchWorker(QThread):
    """
    Worker thread para buscar informações de vídeo sem travar a UI
    """
    
    # Sinais
    progress_updated = pyqtSignal(str)  # Mensagem de progresso
    progress_value = pyqtSignal(int)    # Valor da barra (0-100)
    finished = pyqtSignal(dict, dict)   # (video_info, streams)
    error_occurred = pyqtSignal(str)    # Mensagem de erro
    url_warning = pyqtSignal(str)       # Mensagem de URL inválida

    def __init__(self, url):
        super().__init__()
        self.url = url
        self._cancelled = False

    def run(self):
        """Executa busca em segundo plano"""
        # Tira a Playlist da URL
        if "https://www.youtube.com/" in self.url:
            match = re.search(r'https://www\.youtube\.com/watch\?v=([\w-]+)', self.url)

            if match:
                video_id = match.group(1)

                self.url = f"https://www.youtube.com/watch?v={video_id}"
            else:
                self.url_warning.emit("YouTube URL not found in pasted text.")
                return

        try:
            if self._cancelled:
                return
            
            self.progress_updated.emit("🔍 Extraindo informações do vídeo...")
            
            # Busca informações básicas
            info = get_video_info(self.url)
            
            if not info:
                self.error_occurred.emit("URL inválida ou vídeo não encontrado")
                return
                
            if self._cancelled:
                return
                
            self.progress_updated.emit("🎵 Analisando streams disponíveis...")
            
            # Extrai streams
            streams = get_all_streams_json_from_yt(info)
            
            if self._cancelled:
                return
                
            self.progress_updated.emit("✅ Concluído!")
            
            # Emite resultado
            self.finished.emit(info, streams)
            
        except Exception as e:
            self.error_occurred.emit(f"Erro na busca: {str(e)}")
    
    def cancel(self):
        """Cancela a operação"""
        self._cancelled = True
