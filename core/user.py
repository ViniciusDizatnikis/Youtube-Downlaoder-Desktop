from PyQt5.QtGui import QPixmap
from core.utils import cut_photo_user, get_icons, FileSystemManager
from core.data_File import DataFile

import sys
import json
import getpass
import os
import shutil
import glob
import uuid
import platform
from datetime import datetime


class User:
    """Classe para gerenciar informações e preferências do usuário."""

    def __init__(self):

        # Icones 
        self.icons = get_icons()

        # Carrega dados do arquivo
        self.filename = "userConfig"
        self.user_data_file = DataFile(self.filename)

        # Pasta da foto do Usuario
        self.photo_user_folder = self._get_photo_user_folder()
        self.downloads_folder = self._get_photo_user_downloads() 

        # Se não existir nada no arquivo, inicializa padrões
        if len(self.user_data_file) == 0:
            self._init_default_values()
        
        self._update_last_active_and_sessions()


    #-------------------------------------- Inicialização de valores ------------------------------------------------------

    def _init_default_values(self):
        self._init_user_profile()
        self._init_system_info()
        self._init_stats()
        self._init_download_settings()
        self._init_ui_preferences()
        self._init_system_preferences()

    def _init_user_profile(self):
        self.user_data_file.set_value("user_profile", {
            "username": self._init_username(),
            "user_id": str(uuid.uuid4()),
            "user_photo_profile": "",
            "last_photo_directory": ""
        })

    def _init_system_info(self):
        self.user_data_file.set_value("system_info", {
            "Pc_name": platform.node(),
            "os": platform.system(),
            "os_version": platform.release(),
            "architecture": platform.architecture()[0],
            "python_version": f"{sys.version_info.major}.{sys.version_info.minor}",
            "app_version": "1.0.0",
            "first_install": datetime.now().isoformat(),
            "machine_id": str(uuid.getnode())
        })

    def _init_stats(self):
        self.user_data_file.set_value("stats", {
            "total_downloads": 0,
            "total_mb_downloaded": 0.0,
            "downloads_audio": 0,
            "downloads_video": 0,
            "last_active": datetime.now().isoformat(),
            "sessions_count": 0
        })

    def _init_download_settings(self):
        try:
            default_path = FileSystemManager.create_app_folder("Zynload")

        except Exception:
            default_path = os.path.expanduser("~/Downloads/Zynload")

        self.user_data_file.set_value("download_settings", {
            "default_quality": "",
            "default_format": "",
            "download_path": default_path,
            "pendrive_path": "",
            "create_subfolders": True
        })

    def _init_ui_preferences(self):
        self.user_data_file.set_value("ui_preferences", {
            "theme": "Default",
            "language": "pt-br",
            "window_size": [800, 600],
            "window_position": [100, 100],
            "is_fullscreen": False,
            "is_maximized": False,
            "remember_window_state": True,
            "show_thumbnails": True,
            "easy_download": False
        })
    
    def _init_system_preferences(self):
        self.user_data_file.set_value("system_preferences", {
            "save_history": True,
            "show_warnings": True,
            "askOnUSBConnect": True
        })



    # --------------------------------- Métodos privados ----------------------------------------------------------------------

    def _init_username(self):
        """Retorna o nome de usuário atual."""
        try:
            return getpass.getuser()
        except Exception:
            return "User"
        
    def _get_photo_user_folder(self):

        user_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "userProfile")
        os.makedirs(user_folder, exist_ok=True)

        return user_folder
    
    def _get_photo_user_downloads(self):
        downloads_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "downloads")
        os.makedirs(downloads_folder, exist_ok=True)

        return downloads_folder

    def _clear_previous_photos(self, user_folder: str):
        try:
            for f in glob.glob(os.path.join(user_folder, "*")):
                os.remove(f)

            for f in glob.glob(os.path.join(self.downloads_folder, "*")):
                os.remove(f)

        except Exception as e:
            print(f"[WARN] Não foi possível limpar arquivos antigos: {e}")

    def _update_last_active_and_sessions(self):
        stats = self.user_data_file.get_value("stats", {})
        stats["last_active"] = datetime.now().isoformat()
        stats["sessions_count"] = stats.get("sessions_count", 0) + 1

        self.user_data_file.set_value("stats", stats)
    
    def _set_user_photo_info(self, photo_path: str, last_directory: str, is_download: bool = False):
        profile = self.user_data_file.get_value("user_profile", {})

        profile['user_photo_profile'] = photo_path
        
        if not is_download:
            profile['last_photo_directory'] = last_directory

        self.user_data_file.set_value("user_profile", profile)




    # -------------------------------- Metodos Publicos ---------------------------------------------------------------------------
    
    ## Nome de Usuario =========================================

    def get_username(self):
        return self.user_data_file.get_value("user_profile", {}).get("username", "User")

    def change_username(self, new_name):
        if not new_name:
            return False
        
        profile = self.user_data_file.get_value("user_profile", {})

        if new_name != profile.get("username"):
            profile["username"] = new_name
            self.user_data_file.set_value("user_profile", profile)
            
        return True

    ## Foto do usuário ==========================================

    def get_user_photo_square(self):

        path = self.user_data_file.get_value("user_profile", {}).get("user_photo_profile", "")

        if path and os.path.exists(path):
            return QPixmap(path)
        
        return QPixmap(self.icons.get("user", ""))

    def get_user_photo_circular(self, width, height):
        photo = self.get_user_photo_square()

        return cut_photo_user(photo, width=width, height=height, circular=True)

    def remove_user_photo(self):
        self._clear_previous_photos(self.photo_user_folder)

        profile = self.user_data_file.get_value("user_profile", {})
        profile["user_photo_profile"] = ""

        self.user_data_file.set_value("user_profile", profile)

    def save_and_update_user_photo(self, file_path=None, name="user_photo_profile", is_download: bool = False) -> QPixmap:
        """
        Salva a foto do usuário no diretório padrão, atualiza o JSON com
        o caminho da foto e a última pasta utilizada, e retorna o QPixmap circular.
        """
        if not file_path or not os.path.exists(file_path):
            return None

        pixmap = QPixmap(file_path)
        if pixmap.isNull():
            return None

        # Limpa fotos antigas
        self._clear_previous_photos(self.photo_user_folder)

        dest_path = os.path.join(self.photo_user_folder, f"{name}.png")

        try:
            if isinstance(pixmap, QPixmap):
                pixmap.save(dest_path)
            else:
                ext = os.path.splitext(file_path)[1].lower()
                if ext not in [".png", ".jpg", ".jpeg"]:
                    raise ValueError("Formato inválido, use PNG ou JPG")
                shutil.copy2(file_path, dest_path)

            self._set_user_photo_info(dest_path, os.path.dirname(file_path), is_download=is_download)

            return cut_photo_user(pixmap, pixmap.width(), pixmap.height(), circular=True)

        except Exception as e:
            print(f"[ERROR] Não foi possível salvar a foto: {e}")
            return None

    def get_last_photo_directory(self):
        last_dir = self.user_data_file.get_value("user_profile", {}).get("last_photo_directory")

        if last_dir and os.path.exists(last_dir):
            return last_dir
        try:
            return FileSystemManager.get_desktop_folder()
        except Exception:
            return os.path.expanduser("~")

    
    ## Diretorio de download -------------------------------------------------------------------------------------------

    def set_download_directory(self, directory):
        settings = self.user_data_file.get_value("download_settings", {})

        settings["download_path"] = directory

        self.user_data_file.set_value("download_settings", settings)

    def get_download_directory(self):
        try:
            directory = self.user_data_file.get_value("download_settings", {}).get("download_path", "")

            if directory and os.path.exists(directory):
                return directory
            else:
                return FileSystemManager.get_desktop_folder() 


        except Exception:
            return os.path.expanduser("~")


    def set_directory_pendrive(self, directory):
        settings = self.user_data_file.get_value("download_settings", {})

        settings["pendrive_path"] = directory

        self.user_data_file.set_value("download_settings", settings)
        
        
    def get_directory_pendrive(self):
        try:
            directory = self.user_data_file.get_value("download_settings", {}).get("pendrive_path", "")

            if directory and os.path.exists(directory):
                return directory
            else:
                return "" 


        except Exception:
            return ""

    # Stats ===========================================================================================

    def update_download_stats(self, type, size):
        stats = self.user_data_file.get_value("stats", {})

        stats["total_downloads"] += 1
        stats["total_mb_downloaded"] += size
        stats["downloads_" + type] += 1

        self.user_data_file.set_value("stats", stats)



    # UI Preferences ==================================================================================

    def update_ui_preferences(self=None, size=None, pos=None, is_fullscreen=None, is_maximized=None, remember_window_state=None, easy_download=None, type_=None):
        current = self.user_data_file.get_value("ui_preferences", {})

        if type_ is None:
            current.update({
                "window_size": size,
                "window_position": pos,
                "is_fullscreen": is_fullscreen,
                "is_maximized": is_maximized,
                "remember_window_state": remember_window_state,
                "easy_download": easy_download
            })
    
        self.user_data_file.set_value("ui_preferences", current)

    # System Preferences ==================================================================================
    def update_system_preferences(self, save_history=None, show_warnings=None, askOnUSBConnect=None):
        current = self.user_data_file.get_value("system_preferences", {})

        current.update({
            "save_history": save_history,
            "show_warnings": show_warnings,
            "askOnUSBConnect": askOnUSBConnect
        })

        self.user_data_file.set_value("system_preferences", current)

