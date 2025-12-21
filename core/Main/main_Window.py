# Modulos do Python
from PyQt5 import uic, QtWidgets, QtCore, QtGui
from PyQt5.QtWidgets import (
    QMainWindow,
    QHeaderView,
    QPushButton,
    QApplication,
    QFileDialog,
    QDesktopWidget,
    QAbstractItemView,
    QWidget,
    QHBoxLayout,
    QShortcut,
)
from PyQt5.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QIcon, QKeySequence, QPixmap


import re
import os
import json
import sys
import subprocess
import webbrowser

# Meus modulos
# Workers
from core.worker.download_thumbnail_worker import DownloadThumbnailWorker
from core.worker.change_new_photo_worker import ChangeNewPhotoWorker
from core.worker.video_search_worker import VideoSearchWorker
from core.worker.yt_dlp_worker import YtDlpDownloadWorker

# Interface
from core.Main.dialog_window import DialogWindow
from core.Main.photo_user_window import PhotoUserWindow
from core.Main.history_item import HistoryItem

# Utilitarios
from core.utils import get_icons, format_value
from core.Utils.package_update_checker import PackageUpdateChecker

# Usuario
from core.user import User
from core.history import HistoryManager

# Pendrive
from core.pendrive_detector import PendriveDetector


class MainWindow(QMainWindow):

    # INICIALIZAÇÃO E CONFIGURAÇÃO -----------------------------------------------------------------------------------------------

    def __init__(self):
        super(MainWindow, self).__init__()
        
        self.checker = PackageUpdateChecker()
        self.checker.update_found.connect(self.on_update_found)
        self.checker.check_in_background(mode="updates", package="yt-dlp")

    
        

        # icones e informações do usuario
        self.icons = get_icons()
        self.user = User()
        self.history_manager = HistoryManager()
        self.ui_prefs = self.user.user_data_file.ui_preferences
        self.system_preferences = self.user.user_data_file.system_preferences

        # Preparar a janela
        self.ui = uic.loadUi("./ui/main_Window.ui", self)
        self._config_window()

        # CACHE =======================================
        ## Do Video
        self.current_streams = None
        self.current_video_info = None
        self.current_thumbnail = None
        self.history_cache = None
        self.url = None

        ## Downloads
        self.active_downloads = []

        ## Segundo Plano
        self.search_worker = None
        self.photo_worker = None
        self.thumbnail_worker = None

        ## Do Usuario
        self.photo_dialog = None
        self.menuOpen = False
        self.pendrive_detector = None

        ## Timer
        self.search_animation_timer = None
        self.search_animation_dots = 0
        # ============================================

        if self.system_preferences.get("askOnUSBConnect", False):
            self.init_usb_checker()

        # Configurar componentes
        self._init_icons()
        self._init_user()
        self._connect_buttons()
        self._config_tables()
        self.initSettings()
        
        
    def on_update_found(self, package):
        # Atualiza o pacote em background
        self.checker.update_in_background(package=package)

        # Exibe o aviso
        dialog = DialogWindow(
            parent=self,
            message=f"A new version of {package} is available. Restarting the application to apply the update.",
            title="Update Available",
            dialog_type="info",
        )
        dialog.exec_() 

        python = sys.executable
        script = sys.argv[0]

        # Inicia uma nova instância da aplicação
        subprocess.Popen([python, script])

        # Fecha a janela atual e encerra o app
        self.close()
        sys.exit(0)


    def keyPressEvent(self, event):
        if event.key() == Qt.Key_F11:
            if self.isFullScreen():
                self.showNormal()
            else:
                self.showFullScreen()
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event):
        """Cancela os downloads ao fechar a janela, salva posição e tamanho no .json
        do Usuario"""

        # Posição e tamanho da janela ao fechar
        current_size = [self.width(), self.height()]
        current_pos = [self.x(), self.y()]

        # salva no .json do usuario ui Preferences
        self.user.update_ui_preferences(
            current_size,
            current_pos,
            self.isFullScreen(),
            self.isMaximized(),
            self.settingsValue("rememberstate"),
            self.settingsValue("easydownload"),
        )

        # Cancela os processos que tão em segundo plano
        if self.search_animation_timer:
            self.search_animation_timer.stop()

        if self.search_worker and self.search_worker.isRunning():
            self.search_worker.quit()
            self.search_worker.wait(1000)

        if self.thumbnail_worker and self.thumbnail_worker.isRunning():
            self.thumbnail_worker.quit()
            self.thumbnail_worker.wait(1000)

        if self.photo_worker and self.photo_worker.isRunning():
            self.photo_worker.quit()
            self.photo_worker.wait(1000)

        for worker in self.active_downloads:
            worker.quit()
            worker.wait(1000)

        if self.pendrive_detector and self.pendrive_detector.is_running():
            self.pendrive_detector.stop()
        
        self.user.set_directory_pendrive("")

        event.accept()

    def init_usb_checker(self):
        # Detector de pendrive
        self.pendrive_detector = PendriveDetector()
        self.pendrive_detector.connected.connect(self.on_pendrive_connect)
        self.pendrive_detector.removed.connect(self.on_pendrive_remove)
        self.pendrive_detector.start()

    def usb_checker_on(self):
        self.pendrive_detector.start()

    def usb_checker_off(self):
        self.pendrive_detector.stop()


    # -------------------------------------------------------------------------------------------------------------------------------------------

    # JANELA DO PROGRAMA -------------------------------------------------------------------------------------------------------------------------

    def _config_window(self):
        """Configurar janela e tamanho salvo da ultima sessão do usuario"""

        self.setWindowTitle("Zynload - YouTube Video Downloader")
        self.setWindowIcon(QIcon("./assets/icons/logo.png"))
        self.minimumSize = (800, 600)

        if self.ui_prefs.get("remember_window_state", False) == False:
            return

        if self.ui_prefs.get("is_fullscreen", False):
            self.showFullScreen()
        elif self.ui_prefs.get("is_maximized", False):
            self.showMaximized()
        else:
            if (
                "window_size" in self.ui_prefs
                and self.ui_prefs["remember_window_state"]
            ):

                width, height = self.ui_prefs["window_size"]

                self.resize(width, height)

                if "window_position" in self.ui_prefs:

                    x, y = self.ui_prefs["window_position"]

                    # Verifica se tem a posição na tela
                    if self._is_position_valid(x, y, width, height):
                        self.move(x, y)
                    else:
                        self._center_window()
                else:
                    self._center_window()
            else:
                self.resize(800, 450)
                self._center_window()

    def _is_position_valid(self, x, y, width, height):
        """Verifica se a posição da janela está dentro da tela atual"""

        desktop = QDesktopWidget()
        screen_count = desktop.screenCount()

        # Verifica se a janela ta visivel em alguma tela
        for i in range(screen_count):
            screen_rect = desktop.screenGeometry(i)

            window_right = x + width
            window_bottom = y + height

            overlap_left = max(x, screen_rect.left())
            overlap_top = max(y, screen_rect.top())
            overlap_right = min(window_right, screen_rect.right())
            overlap_bottom = min(window_bottom, screen_rect.bottom())

            if overlap_left < overlap_right and overlap_top < overlap_bottom:
                overlap_area = (overlap_right - overlap_left) * (
                    overlap_bottom - overlap_top
                )
                window_area = width * height

                if overlap_area >= window_area * 0.5:
                    return True

        return False

    def _center_window(self):
        """Centraliza a janela"""

        desktop = QDesktopWidget()
        screen_rect = desktop.screenGeometry()

        x = (screen_rect.width() - self.width()) // 2
        y = (screen_rect.height() - self.height()) // 2

        self.move(x, y)

    # ---------------------------------------------------------------------------------------------------------------------------------------

    #  INFORMAÇÕES DO GUI --------------------------------------------------------------------------------------------------------------------

    def _init_user(self):
        """Carrega dados do usuario"""
        final_pixmap = self.user.get_user_photo_circular(
            self.userIcon.width(), self.userIcon.height()
        )

        self.userIcon.setPixmap(final_pixmap)

        self.headerUsername.setText(f"{self.user.get_username()}")

    def _init_icons(self):
        """Inicializa os ícones dos botões puxando da pasta do projeto"""
        self.menuBtn.setIcon(QIcon(self.icons["menu"]))
        self.videoAreaBtn.setIcon(QIcon(self.icons["videoDownload"]))
        self.historyBtn.setIcon(QIcon(self.icons["history"]))
        self.reportBtn.setIcon(QIcon(self.icons["report"]))
        self.settingsBtn.setIcon(QIcon(self.icons["settings"]))
        self.helpBtn.setIcon(QIcon(self.icons["help"]))
        self.aboutBtn.setIcon(QIcon(self.icons["about"]))
        self.searchBtn.setIcon(QIcon(self.icons["search"]))
        self.gitHub.setIcon(QIcon(self.icons["github"]))
        self.instagram.setIcon(QIcon(self.icons["instagram"]))
        self.linkedin.setIcon(QIcon(self.icons["linkedin"]))

    def _config_tables(self):
        """Configura as tabelas de áudio e vídeo"""
        self.audioTable.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.videoTable.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        self.audioTable.setSelectionMode(QAbstractItemView.NoSelection)
        self.videoTable.setSelectionMode(QAbstractItemView.NoSelection)
        self.easyDownloadArea.setVisible(False)

        if self.ui_prefs.get("easy_download", False):
            self.downloadTable.setVisible(False)
            self.easyDownloadArea.setVisible(True)

    def initSettings(self):
        """Inicializa as configurações na interface"""
        self.rememberStateCB.setChecked(
            self.ui_prefs.get("remember_window_state", False)
        )
        self.easyDownloadCB.setChecked(self.ui_prefs.get("easy_download", False))
        self.showMessagesCB.setChecked(
            self.system_preferences.get("show_warnings", False)
        )
        self.saveHistoryCB.setChecked(
            self.system_preferences.get("save_history", False)
        )
        self.askforUSBCB.setChecked(
            self.system_preferences.get("askOnUSBConnect", False)
        )

        self.usernameLD.setPlaceholderText(
            self.user.user_data_file.user_profile["username"]
        )
        self.directoryLE.setPlaceholderText(
            self.user.user_data_file.download_settings["download_path"]
        )

    def difine_pendrive_directory_ui(self, path):
        self.pendriveDirectoryLE.setPlaceholderText(path)

    def settingsValue(self, value):
        """Retorna o valor das configurações"""
        if value == "easydownload":
            return self.easyDownloadCB.isChecked()
        elif value == "rememberstate":
            return self.rememberStateCB.isChecked()
        elif value == "savehistory":
            return self.saveHistoryCB.isChecked()
        elif value == "showwarnings":
            return self.showMessagesCB.isChecked()
        elif value == "askOnUSBConnect":
            return self.askforUSBCB.isChecked()

        return None

    def update_gui(self, state):
        """Atualiza a interface para o modo Easy Download"""
        if state:
            self.easyDownloadArea.setVisible(True)
            self.downloadTable.setVisible(False)
        else:
            self.easyDownloadArea.setVisible(False)
            self.downloadTable.setVisible(True)

    def update_system_preferences(self):
        """Atualiza as preferências do sistema"""
        # salva no .json do usuario system preference
        self.user.update_system_preferences(
            save_history=self.settingsValue("savehistory"),
            show_warnings=self.settingsValue("showwarnings"),
            askOnUSBConnect=self.settingsValue("askOnUSBConnect"),
        )
        # atualizar o .json em cache
        self.system_preferences = self.user.user_data_file.system_preferences

    def load_history(self):
        """Carrega o histórico de downloads na interface de forma incremental (20 por vez, com carregamento suave)."""

        self.historyCountLbl.setText(
            f"Research Already Done: {self.history_manager.get_history_count()}"
        )

        container = self.ui.historyPageContainer
        layout = container.layout()

        if layout is None:
            layout = QtWidgets.QVBoxLayout(container)
            layout.setContentsMargins(9, 9, 9, 9)
            layout.setSpacing(10)
            container.setLayout(layout)

        # Estado interno de carregamento incremental
        self._history_items = (
            self.history_manager.get_history()
        )  # Já vem invertido (últimos primeiro)
        self._loaded_count = 0
        self._batch_size = 20
        self._loading_more = False  # Evita carregamentos simultâneos

        # Limpa widgets antigos
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        # Adiciona os primeiros itens
        self._add_next_history_batch(layout, container)

        # Conecta o evento de scroll apenas uma vez
        scroll_area = self.ui.scrollArea_3
        scroll_bar = scroll_area.verticalScrollBar()

        if not hasattr(self, "_scroll_connected"):
            scroll_bar.valueChanged.connect(
                lambda: self._on_scroll_history(scroll_bar, layout, container)
            )
            self._scroll_connected = True

    def _add_next_history_batch(self, layout, container):
        """Adiciona o próximo lote de 20 itens de histórico ao layout (com carregamento suave)."""
        if self._loading_more:
            return  # Evita sobreposição

        start = self._loaded_count
        end = start + self._batch_size
        next_items = self._history_items[start:end]

        if not next_items and self._loaded_count == 0:
            # Caso não haja histórico
            empty_label = QtWidgets.QLabel("History is empty, nothing here.", container)
            empty_label.setAlignment(QtCore.Qt.AlignCenter)

            font = QtGui.QFont("Segoe UI", 20, QtGui.QFont.Bold)
            font.setItalic(True)
            empty_label.setFont(font)

            layout.addWidget(empty_label)
            layout.addStretch()
            return

        if not next_items:
            return  # Nada mais a adicionar

        # Remove stretch final (para evitar espaço extra)
        if layout.count() > 0:
            last_item = layout.itemAt(layout.count() - 1)
            if last_item.spacerItem():
                layout.removeItem(last_item)

        self._loading_more = True

        # Adiciona itens suavemente
        def add_next(index=0):
            if index >= len(next_items):
                self._loading_more = False
                self._loaded_count += len(next_items)
                layout.addStretch()
                return

            item_data = next_items[index]
            widget = HistoryItem(item_data, container)
            widget.setSizePolicy(
                QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed
            )
            layout.addWidget(widget)

            # Aguarda 25 ms antes do próximo (suavidade visual)
            QtCore.QTimer.singleShot(25, lambda: add_next(index + 1))

        add_next(0)

    def _on_scroll_history(self, scroll_bar, layout, container):
        """Detecta quando o scroll chega ao final e carrega mais itens com leve atraso."""
        if self._loading_more:
            return  # Evita carregamentos simultâneos

        # Verifica se o scroll está próximo ao fim (40% do final)
        if scroll_bar.value() >= scroll_bar.maximum() - (scroll_bar.pageStep() * 0.4):
            if self._loaded_count < len(self._history_items):
                QtCore.QTimer.singleShot(
                    150, lambda: self._add_next_history_batch(layout, container)
                )

    # ----------------------------------------------------------------------------------------------------------------------------------------

    # GERENCIAMENTO DE AÇÕES DO USUÁRIO---------------------------------------------------------------------------------------------------

    def handle_usb_toggle(self, checked):
        try:
            if checked:
                if self.pendrive_detector is None:
                    self.init_usb_checker()
                elif self.pendrive_detector and not self.pendrive_detector.is_running():
                    self.usb_checker_on()
            else:
                self.usb_checker_off()
        except Exception as e:
            print("USB toggle error:", e)

    def on_pendrive_connect(self, drive, nome):
        self.pendriveDialog = DialogWindow(
            parent=self,
            message=f"The USB drive {drive} {nome} was detected. Would you like to download the files to it?",
            title="PenDrive Connected",
            dialog_type="confirm",
        )

        self.pendriveDialog.confirmed.connect(
            lambda: self.pendrive_accepted(drive, nome)
        )
        self.pendriveDialog.cancelled.connect(
            lambda: print("Main_Window:linha:485 Cancelou o pendrive")
        )
        self.pendriveDialog.exec_()

    def pendrive_accepted(self, drive, nome):
        if hasattr(self, "pendriveDialog") and self.pendriveDialog.isVisible():
            self.pendriveDialog.close()

        pendrive_path = f"{drive}\\"
        selected_folder = QFileDialog.getExistingDirectory(
            self,
            "Select folder on USB drive",
            pendrive_path,
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks,
        )
        if selected_folder:
            self.user.set_directory_pendrive(selected_folder)
            self.difine_pendrive_directory_ui(selected_folder)

    # No seu MainWindow
    def on_pendrive_remove(self, drive, nome):
        if hasattr(self, "pendriveDialog") and self.pendriveDialog.isVisible():
            QTimer.singleShot(0, self.pendriveDialog.close)

        self.user.set_directory_pendrive("")
        self.difine_pendrive_directory_ui("")

    def removeUserPhoto(self):
        """Remove a foto de perfil do usuário, GUI e .json"""

        if self.user.user_data_file.user_profile["user_photo_profile"] != "":
            if self.system_preferences.get("show_warnings", True):
                dialog = DialogWindow(parent=self, message="Photo Removed")
                dialog.exec_()

            QApplication.processEvents()
            self.user.remove_user_photo()

        self.userIcon.setPixmap(self.user.get_user_photo_square())

    def updateUserPhotoUrl(self):
        """Atualiza a URL da foto de perfil do usuário"""

        if self.urlPhotoUserLE.text() == "":
            dialog = DialogWindow(
                parent=self,
                message="Please enter a URL",
                title="Error",
                dialog_type="error",
            )
            dialog.exec_()
            return

        self.photo_worker = ChangeNewPhotoWorker(
            file_path=None,
            width=self.userIcon.width(),
            height=self.userIcon.height(),
            url=self.urlPhotoUserLE.text(),
        )

        self.photo_dialog = DialogWindow(
            parent=self,
            message="Loading image...",
            title="Processing Photo",
            dialog_type="loading",
        )
        self.urlPhotoUserLE.setText("")

        self.photo_worker.progress_updated.connect(self._on_progress_updating_photo)
        self.photo_worker.finished.connect(self._on_photo_finished)
        self.photo_worker.error_occurred.connect(self._on_photo_error)

        self.photo_worker.start()
        self.photo_dialog.show()

    def updateUserPhoto(self):
        """Atualiza a foto de perfil do usuário"""
        initial_dir = self.user.get_last_photo_directory()

        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Photo", initial_dir, "Images (*.png *.jpg *.jpeg)"
        )

        if not file_path:
            return

        if self.photo_worker and self.photo_worker.isRunning():
            self.photo_worker.quit()
            self.photo_worker.wait()

        self.photo_worker = ChangeNewPhotoWorker(
            file_path, self.userIcon.width(), self.userIcon.height()
        )

        self.photo_dialog = DialogWindow(
            parent=self,
            message="Loading image...",
            title="Processing Photo",
            dialog_type="loading",
        )

        # Sinais
        self.photo_worker.progress_updated.connect(self._on_progress_updating_photo)
        self.photo_worker.finished.connect(self._on_photo_finished)
        self.photo_worker.error_occurred.connect(self._on_photo_error)

        self.photo_worker.start()
        self.photo_dialog.exec_()

    def show_window_photo_user(self):
        """Mostra a janela com a foto do usuário em tamanho maior"""
        photo_window = PhotoUserWindow(
            self, self.user.get_user_photo_square(), f"{self.user.get_username()}"
        )
        photo_window.exec_()

    def change_Username(self):
        """Muda o username do usuario"""
        if self.usernameLD.text() == "":
            dialog = DialogWindow(
                parent=self,
                message="Please enter a username",
                title="Error",
                dialog_type="error",
            )
            dialog.exec_()
            return

        if self.user.change_username(self.usernameLD.text()):

            update = self.user.user_data_file.user_profile["username"]

            if update:
                self.usernameLD.setPlaceholderText(self.user.get_username())
                self.usernameLD.setText("")
                self.headerUsername.setText(self.user.get_username())

                if self.system_preferences.get("show_warnings", True):
                    dialog = DialogWindow(
                        parent=self,
                        message="Username Updated",
                        title="Info",
                        dialog_type="info",
                    )
                    dialog.exec_()

    def change_Directory(self):
        directory_path = QFileDialog.getExistingDirectory(
            self,
            "Escolher pasta de downloads",
            self.user.user_data_file.download_settings["download_path"],
        )

        if directory_path:
            self.user.set_download_directory(directory_path)
            self.directoryLE.setPlaceholderText(directory_path)
            if self.system_preferences.get("show_warnings", True):
                dialog = DialogWindow(
                    parent=self,
                    message="Directory Updated",
                    title="Info",
                    dialog_type="info",
                )
                dialog.exec_()

    def clear_history(self):
        """Limpa histórico"""

        if self.history_manager.get_history() == []:
            dialog = DialogWindow(
                parent=self,
                message="History is already empty",
                title="Info",
                dialog_type="info",
            )
            dialog.exec_()
            return

        self.history_manager.clear_history()
        self.load_history()

        if self.system_preferences.get("show_warnings", True):
            success_dialog = DialogWindow(
                parent=self,
                message="History Cleared",
                title="Success",
                dialog_type="info",
            )
            success_dialog.exec_()

    # ----------------------------------------------------------------------------------------------------------------------------------------

    # CONFIGURAÇÃO DE EVENTOS -----------------------------------------------------------------------------------------------------------------

    def _connect_buttons(self):
        """Conecta os botões às suas funções"""

        # Captura de comandos
        shortcut = QShortcut(QKeySequence("Ctrl+Return"), self)
        shortcut.activated.connect(self.searchVideo)

        self.userIcon.mousePressEvent = lambda event: (
            self.show_window_photo_user() if event.button() == Qt.LeftButton else None
        )

        # Download Area ========================================================================================================
        self.videoAreaBtn.clicked.connect(
            lambda: self._navigate_to_page(self.downloadVideoArea, self.videoAreaBtn)
        )

        self.searchBtn.clicked.connect(self.searchVideo)
        self.clearDownloadArea.clicked.connect(self._clear_video_info)

        # Easy Download
        self.downloadAudioEasyBtn.clicked.connect(
            lambda: self.download_audio(easy_download=True)
        )

        self.downloadVideoEasyBtn.clicked.connect(
            lambda: self.download_video_with_audio(easy_download=True)
        )

        self.downloadThumbnailEasyBtn.clicked.connect(self.save_thumbnail)

        # ========================================================================================================================

        # Configurações ==========================================================================================================
        self.settingsBtn.clicked.connect(lambda: self._navigate_to_settings())

        self.easyDownloadCB.clicked.connect(self.update_gui)
        self.showMessagesCB.clicked.connect(self.update_system_preferences)
        self.saveHistoryCB.clicked.connect(self.update_system_preferences)
        self.askforUSBCB.clicked.connect(self.update_system_preferences)
        self.askforUSBCB.toggled.connect(self.handle_usb_toggle)

        self.changeUrlPhotoUserBtn.clicked.connect(self.updateUserPhotoUrl)
        self.changeUsername.clicked.connect(self.change_Username)
        self.changePhotoBtn.clicked.connect(self.updateUserPhoto)
        self.removePhotoBtn.clicked.connect(self.removeUserPhoto)
        self.changeDirectory.clicked.connect(self.change_Directory)
        self.saveImageBtn.clicked.connect(self.save_thumbnail)

        # ========================================================================================================================

        # Menu Lateral =========================================================================================================
        self.selectButton(self.videoAreaBtn)
        self.menuBtn.clicked.connect(self.toggleLeftMenu)
        # =======================================================================================================================

        # histórico ========================================================================================================
        self.historyBtn.clicked.connect(
            lambda: self._navigate_to_page(self.historyPage, self.historyBtn)
        )

        self.historyBtn.clicked.connect(lambda: self.load_history())

        self.clearHistoryBtn.clicked.connect(lambda: self.clear_history())

        # ===================================================================================================================
        
        # Sobre ==========================================================================================================
        self.aboutBtn.clicked.connect( lambda: self._navigate_to_page(self.aboutPage, self.aboutBtn))
        
        self.gitHub.clicked.connect(lambda: webbrowser.open("https://github.com/ViniciusDizatnikis") )
        self.instagram.clicked.connect(lambda: webbrowser.open("https://www.instagram.com/vinix_dz/") )
        self.linkedin.clicked.connect(lambda: webbrowser.open("https://www.linkedin.com/in/viniciusdizatnikis/") )
        # ===================================================================================================================

        # Botões sem página por enquanto
        self.reportBtn.clicked.connect(lambda: self.selectButton(self.reportBtn))
        self.helpBtn.clicked.connect(lambda: self.selectButton(self.helpBtn))

    def _navigate_to_page(self, page, button):
        """Navega para uma página e seleciona o botão"""
        self.stackedWidget.setCurrentWidget(page)
        self.selectButton(button)

    def _navigate_to_settings(self):
        """Navega para configurações e inicializa"""
        self.stackedWidget.setCurrentWidget(self.settingsPage)
        self.selectButton(self.settingsBtn)

    # ---------------------------------------------------------------------------------------------------------------------------------------------

    # NAVEGAÇÃO E MENU ------------------------------------------------------------------------------------------------------------------------

    def toggleLeftMenu(self):
        """Alterna entre menu aberto e fechado"""
        self.menuOpen = False if self.leftMenu.width() == 60 else True
        width = self.leftMenu.width()

        if self.menuOpen:
            newWidth = 60
            self.menuBtn.setIcon(QIcon(self.icons["menu"]))
            QTimer.singleShot(350, self._clear_menu_texts)
        else:
            newWidth = 225
            self.menuBtn.setIcon(QIcon(self.icons["close"]))
            self._set_menu_texts()

        self._animate_menu(width, newWidth)
        self.menuOpen = not self.menuOpen

    def _animate_menu(self, start_width, end_width):
        """Anima a transição do menu"""
        self.animation = QPropertyAnimation(self.leftMenu, b"minimumWidth")
        self.animation.setDuration(300)
        self.animation.setStartValue(start_width)
        self.animation.setEndValue(end_width)
        self.animation.setEasingCurve(QEasingCurve.InOutQuart)
        self.animation.start()

    def _set_menu_texts(self):
        """Define os textos dos botões do menu quando aberto"""
        self.videoAreaBtn.setText("Download Video")
        self.historyBtn.setText("History")
        self.reportBtn.setText("Report")
        self.settingsBtn.setText("Settings")
        self.helpBtn.setText("Help")
        self.aboutBtn.setText("About")

    def _clear_menu_texts(self):
        """Limpa os textos dos botões do menu quando fechado"""
        self.videoAreaBtn.setText("")
        self.historyBtn.setText("")
        self.reportBtn.setText("")
        self.settingsBtn.setText("")
        self.helpBtn.setText("")
        self.aboutBtn.setText("")

    def selectButton(self, btn):
        """Seleciona o botão ativo e desativa os outros"""
        buttons = [
            self.videoAreaBtn,
            self.historyBtn,
            self.reportBtn,
            self.settingsBtn,
            self.helpBtn,
            self.aboutBtn,
        ]
        for b in buttons:
            if b == btn:
                b.setStyleSheet(
                    """
                    background-color: #1b1b27;
                    border-left: 3px solid #cc5bce;
                    font-weight: bold;
                """
                )
            else:
                b.setStyleSheet(
                    """
                    background-color: transparent;
                    border: none;
                    font-weight: normal;
                """
                )

    # -------------------------------------------------------------------------------------------------------------------------------------------

    # INTERFACE DA DOWNLOAD VIDEO AREA --------------------------------------------------------------------------------------------------------

    # botão de Pesquisa
    def disable_search_button(self):
        self.searchBtn.setStyleSheet(
            """
            background-color: gray;
        """
        )
        self.searchBtn.setCursor(Qt.WaitCursor)

    def enable_search_button(self):
        self.searchBtn.setStyleSheet(
            """
            background-color: #cc5bce;
        """
        )
        self.searchBtn.setCursor(Qt.PointingHandCursor)

    # Limpar campos de informações do vídeo
    def _clear_video_info(self):
        if not self.current_video_info and not self.current_streams:
            return

        self.current_streams = None
        self.current_video_info = None
        self.current_thumbnail = None
        self.history_cache = None

        self.videoTitle.setText("Title Video")
        self.videoAuthor.setText("Author Name")
        self.videoLength.setText("Video Length")
        self.videoViews.setText("Views")
        self.videoThumbnail.setPixmap(QPixmap())
        self.videoThumbnail.setText("Insert Link")
        self.audioTable.setRowCount(0)
        self.videoTable.setRowCount(0)
        self.current_video_info = None
        self.current_streams = None
        self.current_thumbnail = None

        self.clearDownloadArea.setEnabled(False)
        self.clearDownloadArea.setStyleSheet(
            """
            QPushButton{
                background-color: gray;
                border-radius: 10px;
                padding: 10px;
                }
        """
        )

    # Warning label (em baixo do capo de digitar a Url)
    def warningMessage(self, message=None, color=None, time=None):
        if message == None:
            print("faltou a mensagem no warning label. \n  main_window.py line:459")
            return

        if color == None:
            print(
                "faltou a cor do texto no warning message. \n  main_window.py line:463"
            )
            return

        self.warningLabel.setText(message)
        self.warningLabel.setStyleSheet(f"color: {color};")
        self.warningLabel.show()

        if time != None:
            QTimer.singleShot(time, self._clearWarningMessage)

    def _clearWarningMessage(self):
        """Limpa o Warning Message"""
        self.warningLabel.setText("")

    def _start_search_animation(self):
        """Inicia animação de loading no warning message"""

        self.search_animation_dots = 0

        # Para timer anterior se existir
        if self.search_animation_timer:
            self.search_animation_timer.stop()

        # Cria novo timer
        self.search_animation_timer = QTimer()
        self.search_animation_timer.timeout.connect(self._update_search_animation)

        # Atualiza o wrning
        self.search_animation_timer.start(500)

        # Primeira mensagem
        self._update_search_animation()

    def _update_search_animation(self):
        """Atualiza animação dos pontos no Warning Label"""

        dots = "." * self.search_animation_dots

        message = f"Looking for Video{dots}"

        self.warningMessage(message=message, color="orange")

        # Cicla de 0 a 3 pontos
        self.search_animation_dots = (self.search_animation_dots + 1) % 4

    def _stop_search_animation(self):
        """Para a animação de busca no Warning Label"""

        self._clearWarningMessage()

        if self.search_animation_timer:
            self.search_animation_timer.stop()
            self.search_animation_timer = None

    # Setando informações do video na interface
    def set_info_video(self, info):
        self.videoTitle.setText(info["title"])
        self.videoAuthor.setText(info["author"])
        self.videoLength.setText(format_value(info["length"], "sec"))
        self.videoViews.setText(format_value(info["views"], "views"))

    # recebe a imagem carregada do segundo plano e seta no campo da thumbnail
    def set_thumbnail_video(self, thumbnail):
        scaled_pixmap = thumbnail.scaled(
            self.videoThumbnail.width(),
            self.videoThumbnail.height(),
            Qt.KeepAspectRatioByExpanding,
            Qt.SmoothTransformation,
        )

        self.videoThumbnail.setPixmap(scaled_pixmap)

    # TABELAS DE RESOLUÇÕES ===========================================

    def make_download_button(self):
        btn = QPushButton("Download")
        btn.setStyleSheet(
            """
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 4px 8px;
                text-align: center;
                font-size: 13px;
                border-radius: 5px;
                font-weight: bold;   
                font-style: italic; 
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """
        )
        btn.setMinimumHeight(25)
        btn.setMaximumHeight(25)
        btn.setMaximumWidth(250)
        btn.setCursor(Qt.PointingHandCursor)
        return btn

    def set_tables_streams(self, json_streams):

        audio_table = self.audioTable
        video_table = self.videoTable

        audio_table.setRowCount(0)
        video_table.setRowCount(0)

        # ----------TABELA DE ÁUDIO ----------
        for stream in json_streams["audio_only"]:

            # itag 18 é video com audio e vem no audio
            if stream["itag"] == "18":
                continue

            row_position = audio_table.rowCount()
            audio_table.insertRow(row_position)

            # fileType → tipo de arquivo
            item_filetype = QtWidgets.QTableWidgetItem("Audio")
            item_filetype.setTextAlignment(Qt.AlignCenter)
            audio_table.setItem(row_position, 0, item_filetype)

            # Format → mime_type + abr
            format_text = f"{stream['mime_type']} ({stream['abr']})"
            item_format = QtWidgets.QTableWidgetItem(format_text)
            item_format.setTextAlignment(Qt.AlignCenter)
            audio_table.setItem(row_position, 1, item_format)

            # Action → tamanho do arquivo
            item_size = QtWidgets.QTableWidgetItem(
                str(format_value(stream["filesize"], "size"))
            )
            item_size.setTextAlignment(Qt.AlignCenter)
            audio_table.setItem(row_position, 2, item_size)

            # Botão de download
            btn_download = self.make_download_button()
            btn_download.clicked.connect(
                lambda checked, s=stream: self.download_audio(s)
            )

            # Container para centralizar o botão
            container = QWidget()
            layout = QHBoxLayout(container)
            layout.addWidget(btn_download)
            layout.setAlignment(Qt.AlignCenter)
            layout.setContentsMargins(0, 0, 0, 0)

            audio_table.setCellWidget(row_position, 3, container)

        # ---------- TABELA DE VÍDEO ----------
        for stream in json_streams["video_only"]:

            row_position = video_table.rowCount()
            video_table.insertRow(row_position)

            # fileType → tipo de arquivo
            item_filetype = QtWidgets.QTableWidgetItem("Vídeo")
            item_filetype.setTextAlignment(Qt.AlignCenter)
            video_table.setItem(row_position, 0, item_filetype)

            # Format → mime_type + res
            format_text = (
                f"{stream['mime_type']} ({stream['res']})"
                if stream.get("res")
                else stream["mime_type"]
            )
            item_format = QtWidgets.QTableWidgetItem(format_text)
            item_format.setTextAlignment(Qt.AlignCenter)
            video_table.setItem(row_position, 1, item_format)

            # Action → tamanho do arquivo
            item_size = QtWidgets.QTableWidgetItem(
                str(format_value(stream["filesize"], "size"))
            )
            item_size.setTextAlignment(Qt.AlignCenter)
            video_table.setItem(row_position, 2, item_size)

            # Botão de download
            btn_download = self.make_download_button()
            btn_download.clicked.connect(
                lambda checked, s=stream: self.download_video_with_audio(s)
            )

            # Container para centralizar o botão
            container = QWidget()
            layout = QHBoxLayout(container)
            layout.addWidget(btn_download)
            layout.setAlignment(Qt.AlignCenter)
            layout.setContentsMargins(0, 0, 0, 0)

            video_table.setCellWidget(row_position, 3, container)

    # -------------------------------------------------------------------------------------------------------------------------------------------

    # BUSCA DE VÍDEOS ---------------------------------------------------------------------------------------------------------------

    def _save_search_history(self, video_info):
        """Salva o vídeo buscado no histórico"""
        if self.system_preferences.get("save_history", False):
            self.history_cache = self.history_manager.add_to_history(
                video_info, self.url
            )

    def _update_search_history_after_download(self, format_, resolution, sizeMB):
        """Atualiza o histórico após download concluído"""
        if self.history_cache:
            updated_entry = self.history_manager.update_after_download(
                video_id=self.history_cache["id"],
                format=format_,
                resolution=resolution,
                sizeMB=sizeMB,
            )
            if updated_entry:
                self.history_cache = updated_entry

    def searchVideo(self):
        """Inicia busca de vídeo em segundo plano"""

        # Pegando a url e limpando campo
        url = self.searchInput.text().strip()
        self.url = url
        self.searchInput.setText("")

        if self.search_worker:
            return

        if not url:
            self.warningMessage(message="Please enter a URL.", color="red", time=3000)
            return

        # Cancela busca anterior se ainda estiver rodando
        if self.search_worker and self.search_worker.isRunning():
            self.search_worker.quit()
            self.search_worker.wait()

        # Cria worker thread para busca
        self.search_worker = VideoSearchWorker(url, "video")

        # Inicia animação no warning message
        self._start_search_animation()

        # Conectando sinais do worker
        self.search_worker.finished.connect(self._on_search_finished)
        self.search_worker.error_occurred.connect(self._on_search_error)
        self.search_worker.url_warning.connect(self._on_url_warning)

        # Inicia busca
        self.disable_search_button()
        self.search_worker.start()

    def _on_search_finished(self, info, streams):
        """Callback quando busca termina com sucesso"""
        try:
            # Atualiza cache
            self.current_video_info = info
            self.current_streams = streams
            

            # Salva no histórico
            self._save_search_history(video_info=info)

            # habilita o clear video info
            self.clearDownloadArea.setEnabled(True)
            self.clearDownloadArea.setStyleSheet(
                """
                        QPushButton{
                            background-color: #cc5bce;
                            border-radius: 10px;
                            padding: 10px;
                            }

                            QPushButton:hover {
                            background-color: rgb(154, 69, 157);
                            }
                    """
            )

            # Atualiza interface
            self.fetch_thumbnail(info["thumbnail_url"])

            QTimer.singleShot(480, lambda: self.set_info_video(info))
            self.set_tables_streams(streams)

            # Tira o search_worker
            self.search_worker.quit()
            self.search_worker = None

            # Para animação
            self._stop_search_animation()
            self.enable_search_button()

            self.warningMessage(
                message="Video found successfully!", color="green", time=3000
            )

        except Exception as e:
            print(e)

            # Tira o search_worker
            self.search_worker.quit()
            self.search_worker = None

            # Para animação
            self._stop_search_animation()
            self.enable_search_button()

            dialog_window = DialogWindow(
                message=str(e), title="Error", parent=self, dialog_type="info"
            )
            dialog_window.exec_()

    def _on_search_error(self, error_message):
        """Callback quando busca falha"""
        # Tira o search_worker
        self.search_worker.quit()
        self.search_worker = None

        # Para animação
        self._stop_search_animation()
        self.enable_search_button()

        dialog_window = DialogWindow(
            message=error_message, title="Error", parent=self, dialog_type="info"
        )
        dialog_window.exec_()

    def _on_url_warning(self, message):
        self.search_worker.quit()
        self.search_worker = None

        # Para animação
        self._stop_search_animation()
        self.enable_search_button()

        self.warningMessage(message=message, color="red", time=3000)

    # -------------------------------------------------------------------------------------------------------------------------------------------

    # DOWNLOADS DE MÍDIA ---------------------------------------------------------------------------------------------------------------------

    ## Serviço de Thumbnail ==================================================================================================================

    def fetch_thumbnail(self, url):
        self.thumbnail_worker = DownloadThumbnailWorker(url=url)
        self.thumbnail_worker.finished.connect(self._on_thumbnail_download_finished)
        self.thumbnail_worker.error_occurred.connect(self._on_download_error)
        self.thumbnail_worker.start()

    def save_thumbnail(self):
        """Salva a Thumbnail do Usuário no diretório escolhido."""

        if not self.current_thumbnail:
            dialog_window = DialogWindow(
                message="No Video Loaded",
                title="Warning",
                parent=self,
                dialog_type="info",
            )
            dialog_window.exec_()
            return

        filename = re.sub(r'[\\/*?:"<>|]', "", self.current_video_info["title"])

        directory_path = self.user.get_directory_pendrive()
        if not directory_path or not os.path.exists(directory_path):
            directory_path = self.user.get_download_directory()

        default_path = os.path.join(
            directory_path,
            f"{filename}.png",
        )

        if self.current_thumbnail.save(default_path):
            dialog_window = DialogWindow(
                parent=self,
                message=f"Audio Downloaded Successfully!\n{default_path}",
                dialog_type="directory",
                dir_=default_path,
            )
        else:
            dialog_window = DialogWindow(
                message="Unable to save thumbnail",
                title="Error",
                parent=self,
                dialog_type="info",
            )

        dialog_window.exec_()

    ## Serviço de Audio ====================================================================================================================

    def download_audio(self, stream=None, easy_download=False):
        """Baixa um arquivo de áudio usando threading"""

        if easy_download:
            if self.current_video_info and self.current_streams:
                stream = self.current_streams["audio_only"][0]

        if not stream or not self.current_video_info:
            dialog_window = DialogWindow(
                message="Video Information Not Found",
                title="Error",
                parent=self,
                dialog_type="info",
            )
            dialog_window.exec_()
            return

        # worker para Baixar em Segundo plano
        worker = YtDlpDownloadWorker(
            video_info=self.current_video_info,
            download_type="audio",
            stream=stream,
            user=self.user,
        )

        self._update_search_history_after_download(
            stream["mime_type"],
            stream.get("abr", "Unknown"),
            stream.get("filesize", "0"),
        )

        # Carregamento
        progress_dialog = DialogWindow(
            parent=self,
            message="Preparing Download...",
            title="Download Áudio",
            dialog_type="loading",
        )

        # Conecta sinais
        worker.progress_updated.connect(progress_dialog.setProgress)
        worker.status_updated.connect(progress_dialog.setMessage)
        worker.finished.connect(
            lambda file: self._on_audio_download_finished(file, progress_dialog, stream)
        )
        worker.error_occurred.connect(
            lambda error: self._on_download_error(error, progress_dialog)
        )

        # Inicia download
        self.active_downloads.append(worker)
        worker.start()
        progress_dialog.exec_()

    ## Serviço de Vídeo + Áudio ================================================================================================================

    def download_video_with_audio(self, video_stream=None, easy_download=False):
        """Baixa vídeo com áudio usando threading (combina automaticamente)"""

        if easy_download:
            if self.current_video_info and self.current_streams:
                video_stream = self.current_streams["video_only"][0]

        if not video_stream or not self.current_video_info:
            dialog_window = DialogWindow(
                message="Video Information Not Found",
                title="Error",
                parent=self,
                dialog_type="info",
            )
            dialog_window.exec_()
            return

        # Encontra o melhor áudio disponível
        audio_stream = self._find_best_audio_stream()

        if not audio_stream:
            dialog_window = DialogWindow(
                message="No audio to combine with video",
                title="Error",
                parent=self,
                dialog_type="info",
            )
            dialog_window.exec_()
            return

        # Diretorio para onde baixar
        download_path = self.user.user_data_file.download_settings["download_path"]

        if download_path == "":
            dialog_window = DialogWindow(
                message="Download Path Not found",
                title="Error",
                parent=self,
                dialog_type="info",
            )
            dialog_window.exec_()
            return

        # worker para Baixar em Segundo plano
        worker = YtDlpDownloadWorker(
            video_info=self.current_video_info,
            download_type="video_with_audio",
            user=self.user,
            video_stream=video_stream,
            audio_stream=audio_stream,
        )

        self._update_search_history_after_download(
            video_stream["mime_type"],
            video_stream.get("res", "Unknown"),
            video_stream.get("filesize", "0"),
        )

        # Carregamento
        progress_dialog = DialogWindow(
            parent=self,
            message="Preparing Download...",
            title="Download Video + Audio",
            dialog_type="loading",
        )

        # Conecta sinais
        worker.progress_updated.connect(progress_dialog.setProgress)
        worker.status_updated.connect(progress_dialog.setMessage)
        worker.finished.connect(
            lambda file: self._on_video_audio_download_finished(
                file, progress_dialog, video_stream, audio_stream
            )
        )
        worker.error_occurred.connect(
            lambda error: self._on_download_error(error, progress_dialog)
        )

        # Inicia download
        self.active_downloads.append(worker)
        worker.start()
        progress_dialog.exec_()

    def _find_best_audio_stream(self):
        """Encontra o melhor stream de áudio disponível"""
        if not self.current_streams or not self.current_streams.get("audio_only"):
            return None

        return self.current_streams["audio_only"][0]

    # ----------------------------------------------------------------------------------------------------------------------------------------------

    # CALLBACKS DE DOWNLOAD THREADING ----------------------------------------------------------------------------------------------------------

    ## Atualizar Foto do Usuario ===============================================================================================================

    def _on_photo_finished(self, result_pixmap):
        try:
            # Fecha o carregamento
            if self.photo_dialog:
                self.photo_dialog.hide()
                self.photo_dialog = None

            # Apaga o worker
            if self.photo_worker and self.photo_worker.isRunning():
                self.photo_worker.quit()
                self.photo_worker.wait()

            # Atualiza a foto na interface
            self.userIcon.setPixmap(result_pixmap)

            if self.system_preferences.get("show_warnings", True):
                success_dialog = DialogWindow(
                    parent=self,
                    message="Photo updated successfully!",
                    title="Warning",
                    dialog_type="info",
                )
                success_dialog.exec_()

        except Exception as e:
            error_dialog = DialogWindow(
                parent=self, message=e, title="Error", dialog_type="info"
            )
            error_dialog.exec_()

    def _on_progress_updating_photo(self, progress, message):
        self.photo_dialog.setMessage(message)
        self.photo_dialog.setProgress(progress)

    def _on_photo_error(self, error_message):

        # Apaga o worker
        if self.photo_worker and self.photo_worker.isRunning():
            self.photo_worker.quit()
            self.photo_worker.wait()

        # fecha o dialogo e mostra mensagem de erro
        if self.photo_dialog:
            self.photo_dialog.hide()
            self.photo_dialog = None

        error_dialog = DialogWindow(
            parent=self, message=error_message, title="Error", dialog_type="info"
        )
        error_dialog.exec_()

    ## Download da Thumbnail ================================================================================================================

    def _on_thumbnail_download_finished(self, thumbnail):
        self.current_thumbnail = thumbnail
        self.set_thumbnail_video(thumbnail)

    ## Downaload Audio ======================================================================================================================

    def _on_audio_download_finished(self, file_path, progress_dialog, stream):
        """Callback quando download de áudio termina"""

        # Fecha o Carregamento
        progress_dialog.close()

        # Remove worker da lista de downloads ativos
        if self.sender() in self.active_downloads:
            self.active_downloads.remove(self.sender())

        # Mostra sucesso
        success_dialog = DialogWindow(
            parent=self,
            message=f"Audio Downloaded Successfully!\n{file_path}",
            dialog_type="directory",
            dir_=file_path,
        )
        success_dialog.exec_()

    def _on_video_audio_download_finished(
        self, file_path, progress_dialog, video_stream, audio_stream
    ):
        """Callback quando download de vídeo+áudio termina"""

        # Fecha o Carregamento
        progress_dialog.close()

        # Remove worker da lista de downloads ativos
        if self.sender() in self.active_downloads:
            self.active_downloads.remove(self.sender())

        # Atualiza estatísticas
        total_size = video_stream.get("filesize", 0) + audio_stream.get("filesize", 0)

        self.user.update_download_stats("video", total_size)

        # Mostra sucesso
        success_dialog = DialogWindow(
            parent=self,
            message=f"Audio Downloaded Successfully!\n{file_path}",
            dialog_type="directory",
            dir_=file_path,
        )
        success_dialog.exec_()

    ## Callback de Erro ======================================================================================================================

    def _on_download_error(self, error_message, progress_dialog=None):
        """Callback quando há erro no download"""

        if progress_dialog:
            progress_dialog.close()

        # Remove worker da lista de downloads ativos
        if self.sender() in self.active_downloads:
            self.active_downloads.remove(self.sender())

        # Mostra erro específico para FFmpeg
        if "ffmpeg" in error_message.lower():
            error_dialog = DialogWindow(
                parent=self,
                message="Error in ffmpeg",
                title="Error",
                dialog_type="info",
            )
            error_dialog.exec_()
        else:
            error_dialog = DialogWindow(
                parent=self, message=error_message, title="Error", dialog_type="info"
            )
            error_dialog.exec_()


# -----------------------------------------------------------------------------------------------------------------------------------------
