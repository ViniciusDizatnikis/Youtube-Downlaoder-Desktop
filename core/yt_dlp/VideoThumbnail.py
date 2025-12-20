import requests
from PyQt5.QtGui import QPixmap

class ThumbnailDownloader:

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
            
            print(f"Erro VideoThumbnail.py:")
            print(e)
            
            return None
