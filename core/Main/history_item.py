import json
import webbrowser
from PyQt5 import uic
from PyQt5.QtWidgets import QFrame
from core.history import HistoryManager
from core.utils import format_value


class HistoryItem(QFrame):
    def __init__(self, video, parent=None):
        super().__init__(parent)

        self.history_manager = HistoryManager()
        self.video_id = video.get("id")

        # Carrega a interface do item de histórico
        uic.loadUi("./ui/history_item.ui", self)

        # Conecta os botões
        self.openUrlBtn.clicked.connect(lambda: self.open_url(video.get("url")))
        self.delBtn.clicked.connect(self.delete_item)

        # Preenche os labels com as informações do vídeo
        self.titleVideoLbl.setText(video.get("title", "Sem título"))
        self.authorLbl.setText(video.get("author", "Desconhecido"))

        self.lengthLbl.setText(f'Length: {format_value(video.get("length", "Null"), "sec")}')
        self.statusLbl.setText(f'Status: {video.get("status", "unknown")}')
        self.searchedAtLbl.setText(f'Searched at: {video.get("searchedAt", "Null")}')

        self.sizeMbLbl.setText(f'SizeMB: {video.get("sizeMB", "Null")}')
        self.formatLbl.setText(f'Format: {video.get("format", "Null")}')
        self.resolutionLbl.setText(f'Resolution: {video.get("resolution", "Null")}')

    def open_url(self, url):
        """Abre o link do vídeo no navegador padrão."""
        if url:
            webbrowser.open(url)

    def delete_item(self):
        """Remove o item do histórico e o exclui da interface."""
        self.history_manager.del_item(self.video_id)
        self.setParent(None)
        self.deleteLater()
