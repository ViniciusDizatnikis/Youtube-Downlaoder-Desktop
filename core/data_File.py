import os
import json
from typing import Any, Dict, Iterator


class DataFile:
    """
    Classe para gerenciar arquivos JSON de forma simples e persistente.
    Permite acesso aos dados como atributos da classe.
    """

    def __init__(self, filename: str):
        
        if not filename.endswith('.json'):
            filename += '.json'

        self._filename = filename
        self._data_file = self._get_data_file()

        self._archive_json: Dict[str, Any] = {}
        self._last_mtime: float = 0

        self.reload() 

    # ---------------- PRIVADOS ----------------

    def _get_data_file(self) -> str:
        """Retorna o caminho do arquivo JSON da pasta Data."""
        project_folder = os.path.dirname(os.path.abspath(__file__))
        data_folder = os.path.join(project_folder, "..", "data")

        os.makedirs(data_folder, exist_ok=True)

        file_path = os.path.join(data_folder, self._filename)

        # cria o arquivo se não existir
        if not os.path.exists(file_path):
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump({}, f, ensure_ascii=False)

        return file_path

    def _save(self) -> None:
        """Salva os dados no arquivo JSON."""
        try:
            temp_path = self._data_file + ".tmp"
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(self._archive_json, f, indent=4, ensure_ascii=False)
            os.replace(temp_path, self._data_file)
        except Exception as e:
            print(f"Erro ao salvar dados: {e}")

    # ---------------- PÚBLICOS ----------------

    def reload(self) -> None:
        try:

            mtime = os.path.getmtime(self._data_file)

            if mtime != self._last_mtime:

                with open(self._data_file, "r", encoding="utf-8") as f:
                    self._archive_json = json.load(f)
                self._last_mtime = mtime
                
        except (FileNotFoundError, json.JSONDecodeError):
            self._archive_json = {}

    def set_value(self, key: str, value: Any) -> None:
        """Define um valor para uma chave no arquivo JSON."""
        self._archive_json[key] = value
        self._save()

    def get_value(self, key: str, default: Any = None) -> Any:
        """Retorna o valor associado à chave do arquivo JSON."""
        self.reload()
        return self._archive_json.get(key, default)

    def delete_value(self, key: str, save: bool = True) -> bool:
        """Remove um valor do arquivo JSON."""
        if key in self._archive_json:
            del self._archive_json[key]
            if save:
                self._save()
            return True
        return False

    def clear(self, save: bool = True) -> None:
        """Limpa os dados do arquivo JSON."""
        self._archive_json = {}
        if save:
            self._save()

    def update(self, other_dict: Dict[str, Any], save: bool = True) -> None:
        """Atualiza os dados com outro dicionário."""
        self._archive_json.update(other_dict)
        if save:
            self._save()

    def to_dict(self) -> Dict[str, Any]:
        """Retorna uma cópia do dicionário de dados."""
        return dict(self._archive_json)

    # ---------------- ITERAÇÃO ----------------

    def keys(self):
        return self._archive_json.keys()

    def values(self):
        return self._archive_json.values()

    def items(self):
        return self._archive_json.items()

    def __len__(self) -> int:
        return len(self._archive_json)

    def __iter__(self) -> Iterator[str]:
        return iter(self._archive_json)

    def __contains__(self, key: str) -> bool:
        return key in self._archive_json

    # ---------------- ATRIBUTOS ----------------

    def __setattr__(self, key: str, value: Any) -> None:
        # garante que atributos internos não sejam salvos no JSON
        if key.startswith("_"):
            super().__setattr__(key, value)
        else:
            self._archive_json[key] = value
            self._save()

    def __getattr__(self, key: str) -> Any:
        self.reload()
        if key in self._archive_json:
            return self._archive_json[key]
        raise AttributeError(f"'{self.__class__.__name__}' não tem atributo '{key}'")

    # ---------------- REPRESENTAÇÃO ----------------

    def __repr__(self) -> str:
        return f"<DataFile '{self._filename}' com {len(self)} chave(s)>"
