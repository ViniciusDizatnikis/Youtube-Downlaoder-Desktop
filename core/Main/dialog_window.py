from PyQt5 import QtWidgets, uic
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import QTimer, pyqtSignal, Qt
import os
import subprocess
import platform


class DialogWindow(QtWidgets.QDialog):
    """
    Janela de diálogo versátil com 4 tipos:
    1. INFO       - Apenas informação com botão OK
    2. CONFIRM    - Confirmação com botões Yes/No
    3. LOADING    - Loading com barra de progresso
    4. DIRECTORY  - Seleção de diretório (Ok/Open)
    """

    # Sinais
    confirmed = pyqtSignal()          # Emitido quando usuário confirma
    cancelled = pyqtSignal()          # Emitido quando usuário cancela

    TYPE_INFO = "info"
    TYPE_CONFIRM = "confirm"
    TYPE_LOADING = "loading"
    TYPE_DIRECTORY = "directory"

    def __init__(self, message="", title="Dialog", parent=None, dialog_type=None, dir_=None):
        super().__init__(parent)

        uic.loadUi("./ui/dialog_Window.ui", self)

        self.dir_ = dir_


        if dialog_type == self.TYPE_LOADING:
            self.dialog_type = self.TYPE_LOADING
        elif dialog_type == self.TYPE_CONFIRM:
            self.dialog_type = self.TYPE_CONFIRM
        elif dialog_type == self.TYPE_DIRECTORY:
            self.dialog_type = self.TYPE_DIRECTORY
        else:
            self.dialog_type = self.TYPE_INFO

        self._setup_window(title)
        self._setup_dialog(message)

    def keyPressEvent(self, event):
        if self.dialog_type == self.TYPE_LOADING and event.key() == Qt.Key_Escape:
            event.ignore()
        else:
            super().keyPressEvent(event)

    def _setup_window(self, title):
        self.setWindowTitle(title)
        self.setWindowIcon(QIcon("./assets/icons/logo.png"))

    def _setup_dialog(self, message):
        self.messageLbl.setText(message)

        if self.dialog_type == self.TYPE_LOADING:
            self._setup_loading_dialog()
        elif self.dialog_type == self.TYPE_CONFIRM:
            self._setup_confirm_dialog()
        elif self.dialog_type == self.TYPE_DIRECTORY:
            self._setup_directory_dialog()
        else:
            self._setup_info_dialog()

    def _setup_info_dialog(self):
        self.progressBar.setVisible(False)
        self.cancelBtn.setVisible(False)
        self.confirmBtn.setVisible(False)

        self.okBtn.setVisible(True)
        self.okBtn.clicked.connect(self.accept)

    def _setup_confirm_dialog(self):
        self.progressBar.setVisible(False)
        self.okBtn.setVisible(False)

        self.confirmBtn.setText("Yes")
        self.confirmBtn.clicked.connect(self._on_confirmed)
        self.confirmBtn.setVisible(True)

        self.cancelBtn.setText("No")
        self.cancelBtn.clicked.connect(self._on_cancelled)
        self.cancelBtn.setVisible(True)

    def _setup_directory_dialog(self):
        self.progressBar.setVisible(False)
        self.okBtn.setVisible(False)
        self.messageLbl.setWordWrap(True)

        self.confirmBtn.setText("Ok")
        self.confirmBtn.clicked.connect(self._on_confirmed)
        self.confirmBtn.setVisible(True)

        self.cancelBtn.setText("Open")
        self.cancelBtn.clicked.connect(lambda: self._on_open_directory(self.dir_))
        self.cancelBtn.setVisible(True)

    def _setup_loading_dialog(self):
        self.progressBar.setVisible(True)
        self.progressBar.setValue(5)

        self.okBtn.setVisible(False)
        self.confirmBtn.setVisible(False)
        self.cancelBtn.setVisible(False)

        self.setWindowFlag(Qt.WindowCloseButtonHint, False)
        self.setWindowFlag(Qt.WindowMinimizeButtonHint, False)
        self.setWindowFlag(Qt.WindowMaximizeButtonHint, False)
        self.setWindowFlags(self.windowFlags())  

    def _on_confirmed(self):
        self.confirmed.emit()
        self.accept()

    def _on_cancelled(self):
        self.cancelled.emit()
        self.reject()

    def _on_open_directory(self, dir_):
        """Abre o diretório no Explorer (ou equivalente)"""
        # Verifica se o diretório existe
        if not os.path.exists(dir_):
            self._setup_directory_dialog()
            self.messageLbl.setText("Directoory not found.")
            self.setWindowTitle("error")
            self.cancelBtn.setVisible(False)
            return
        
        self.accept()
        directory_to_open = os.path.dirname(dir_)

        # Determina o comando para abrir o diretório com base no sistema operacional
        system = platform.system()
        if system == "Windows":
            os.startfile(directory_to_open) 
        elif system == "Darwin": 
            subprocess.run(["open", directory_to_open])
        else: 
            subprocess.run(["xdg-open", directory_to_open])

    # Métodos thread-safe
    def setProgress(self, value):
        if self.dialog_type == self.TYPE_LOADING:
            QTimer.singleShot(0, lambda: self.progressBar.setValue(value))

    def setMessage(self, message):
        QTimer.singleShot(0, lambda: self.messageLbl.setText(message))

    def setTitle(self, title):
        QTimer.singleShot(0, lambda: self.setWindowTitle(title))

    # Métodos estáticos
    @staticmethod
    def show_info(message, title="Information", parent=None):
        dialog = DialogWindow(message, title, parent, DialogWindow.TYPE_INFO)
        dialog.show()
        return dialog

    @staticmethod
    def show_confirm(message, title="Confirmation", parent=None):
        dialog = DialogWindow(message, title, parent, DialogWindow.TYPE_CONFIRM)
        return dialog

    @staticmethod
    def show_loading(message="Please wait...", title="Loading", parent=None):
        dialog = DialogWindow(message, title, parent, DialogWindow.TYPE_LOADING)
        dialog.show()
        return dialog

    @staticmethod
    def show_directory(message="Select directory:", title="Directory", parent=None):
        dialog = DialogWindow(message, title, parent, DialogWindow.TYPE_DIRECTORY)
        return dialog

