from datetime import datetime
from typing import List, Optional, Dict

from core.data_File import DataFile
from core.utils import format_value


class HistoryManager:
    """Gerencia o histórico de downloads."""

    def __init__(self):
        self.filename = "history"
        self.history_data_file = DataFile(self.filename)
        if len(self.history_data_file) == 0:
            self._init_default_values()

    def _init_default_values(self) -> None:
        """Inicializa os valores padrão no arquivo de histórico."""
        self.history_data_file.set_value("index", 0)
        self.history_data_file.set_value("downloadHistory", [])

    def get_history(self) -> List[Dict]:
        """Retorna a lista completa do histórico de downloads."""
        return self.history_data_file.get_value("downloadHistory", [])

    def get_history_count(self) -> int:
        """Retorna a quantidade de pesquisas feitas."""
        return self.history_data_file.get_value("index", 0)

    def add_to_history(self, video: Dict, url: Optional[str] = None) -> Dict:
        """Adiciona um vídeo ao histórico de pesquisas."""
        # Atualiza contador de pesquisas
        index_history = self.history_data_file.get_value("index", 0)
        self.history_data_file.set_value("index", index_history + 1)

        history = self.get_history()
        used_ids = {item["id"] for item in history}

        # Gerar ID único incremental
        video_id = max(used_ids, default=0) + 1

        video_entry = {
            "id": video_id,
            "title": video.get("title", "Sem título"),
            "url": url or "Null",
            "thumbnail": video.get("thumbnail_url", "Null"),
            "status": "searched",
            "author": video.get("author", "Desconhecido"),
            "length": video.get("length", "Null"),
            "format": None,
            "resolution": None,
            "sizeMB": None,
            "searchedAt": format_value(datetime.now().isoformat(), "date"),
        }

        history.append(video_entry)
        self.history_data_file.set_value("downloadHistory", history)

        return video_entry

    def update_after_download(self, video_id: int, format: str, resolution: str) -> Optional[Dict]:
        """Atualiza um vídeo no histórico após download concluído."""
        history = self.get_history()

        for entry in history:
            if entry["id"] == video_id:
                entry.update({
                    "format": format,
                    "resolution": resolution,
                    "status": "downloaded"
                })
                self.history_data_file.set_value("downloadHistory", history)
                return entry
        return None

    def del_item(self, video_id: int) -> bool:
        """Remove um vídeo específico do histórico."""
        history = self.get_history()
        updated_history = [entry for entry in history if entry["id"] != video_id]

        if len(updated_history) != len(history):
            self.history_data_file.set_value("downloadHistory", updated_history)
            return True
        return False

    def clear_history(self) -> None:
        """Limpa todo o histórico de downloads."""
        self.history_data_file.set_value("downloadHistory", [])
