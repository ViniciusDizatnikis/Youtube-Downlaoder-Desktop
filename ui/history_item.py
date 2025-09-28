import json
from PyQt5 import uic
from PyQt5.QtWidgets import QFrame
from core.history import HistoryManager
import webbrowser

from core.utils import format_value

class HistoryItem(QFrame):
    def __init__(self, video, parent=None):
        super().__init__(parent)

        print(json.dumps(video, indent=4, ensure_ascii=False))
        self.history_manager = HistoryManager()
        self.video_id = video.get("id")

        uic.loadUi("./ui/history_item.ui", self)

        # Conecta botão
        self.openUrlBtn.clicked.connect(lambda: self.open_url(video.get("url")))
        self.delBtn.clicked.connect(self.delete_item)

        # Preenche labels de texto
        self.titleVideoLbl.setText(video.get("title", "Sem título"))
        self.authorLbl.setText(video.get("author", "Desconhecido"))

        self.lengthLbl.setText(f'Length: {format_value(video.get("length", "Null"), "sec")}')
        self.statusLbl.setText(f'Status: {video.get("status", "unknown")}')
        self.searchedAtLbl.setText(f'Searched at: {video.get("searchedAt", "Null")}')

        self.sizeMbLbl.setText(f'SizeMB: {video.get("sizeMB", "Null")}')
        self.formatLbl.setText(f'Format: {video.get("format", "Null")}')
        self.resolutionLbl.setText(f'Resolution: {video.get("resolution", "Null")}')

    def open_url(self, url):
        if url:
            webbrowser.open(url)
    
    def delete_item(self):
        self.history_manager.del_item(self.video_id)
        self.setParent(None)
        self.deleteLater()


