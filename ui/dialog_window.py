"""
DialogWindow - Janela de diálogo com 3 tipos diferentes
"""

from PyQt5 import QtWidgets, uic
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import QTimer, pyqtSignal, Qt


class DialogWindow(QtWidgets.QDialog):
    """
    Janela de diálogo versátil com 3 tipos:
    1. INFO - Apenas informação com botão OK
    2. CONFIRM - Confirmação com botões Sim/Não 
    3. LOADING - Loading com barra de progresso
    """
    
    # Sinais para confirmação
    confirmed = pyqtSignal()  # Emitido quando usuário clica "Sim"
    cancelled = pyqtSignal()  # Emitido quando usuário clica "Não" ou cancela
    
    # Tipos de diálogo
    TYPE_INFO = "info"
    TYPE_CONFIRM = "confirm" 
    TYPE_LOADING = "loading"
    
    def __init__(self, message="", title="Dialog", parent=None, dialog_type=None):
        super().__init__(parent)
        
        uic.loadUi("./ui/dialog_Window.ui", self)
        
        # Determina tipo do diálogo
        if dialog_type == self.TYPE_LOADING:
            self.dialog_type = self.TYPE_LOADING
        elif dialog_type == self.TYPE_CONFIRM:
            self.dialog_type = self.TYPE_CONFIRM
        else:
            self.dialog_type = self.TYPE_INFO
        
        self._setup_window(title)
        self._setup_dialog(message)

    def keyPressEvent(self, event):
        """Ignora Esc no tipo LOADING, mantém comportamento normal para outros"""
        if self.dialog_type == self.TYPE_LOADING and event.key() == Qt.Key_Escape:
            # Ignora Esc
            event.ignore()
        else:
            super().keyPressEvent(event)
        
    def _setup_window(self, title):
        """Configura janela básica"""
        self.setWindowTitle(title)
        self.setWindowIcon(QIcon("./assets/icons/logo.png"))
    
    def _setup_dialog(self, message):
        """Configura elementos baseado no tipo"""
        self.messageLbl.setText(message)
        
        if self.dialog_type == self.TYPE_LOADING:
            self._setup_loading_dialog()
        elif self.dialog_type == self.TYPE_CONFIRM:
            self._setup_confirm_dialog()
        else:  
            self._setup_info_dialog()
    
    def _setup_info_dialog(self):
        """Configura diálogo de informação - apenas OK"""
        # Esconde elementos desnecessários
        self.progressBar.setVisible(False)
        self.cancelBtn.setVisible(False)
        self.confirmBtn.setVisible(False)
        
        # Mostra e configura botão OK
        self.okBtn.setVisible(True)
        self.okBtn.clicked.connect(self.accept)
    
    def _setup_confirm_dialog(self):
        """Configura diálogo de confirmação - Sim/Não"""
        # Esconde elementos desnecessários
        self.progressBar.setVisible(False)
        self.okBtn.setVisible(False)
        
        # Configura botões Sim/Não
        self.confirmBtn.setText("Yes")
        self.confirmBtn.clicked.connect(self._on_confirmed)
        self.confirmBtn.setVisible(True)
        
        self.cancelBtn.setText("No")
        self.cancelBtn.clicked.connect(self._on_cancelled)
        self.cancelBtn.setVisible(True)
    
    def _setup_loading_dialog(self):
        """Configura diálogo de loading - apenas barra de progresso"""
        # Mostra barra de progresso
        self.progressBar.setVisible(True)
        self.progressBar.setValue(5)
        
        # Esconde todos os botões
        self.okBtn.setVisible(False)
        self.confirmBtn.setVisible(False)
        self.cancelBtn.setVisible(False)
        self.setWindowFlag(Qt.WindowCloseButtonHint, False)  # remove o X de fechar
        self.setWindowFlag(Qt.WindowMinimizeButtonHint, False)  #  remove minimizar
        self.setWindowFlag(Qt.WindowMaximizeButtonHint, False)  #  remove maximizar
    
    def _on_confirmed(self):
        """Callback quando usuário confirma"""
        self.confirmed.emit()
        self.accept()
    
    def _on_cancelled(self):
        """Callback quando usuário cancela"""
        self.cancelled.emit()
        self.reject()
    
    # Métodos thread-safe para atualização
    def setProgress(self, value):
        """Atualiza progresso (apenas para TYPE_LOADING)"""
        if self.dialog_type == self.TYPE_LOADING:
            QTimer.singleShot(0, lambda: self.progressBar.setValue(value))
    
    def setMessage(self, message):
        """Atualiza mensagem de forma thread-safe"""
        QTimer.singleShot(0, lambda: self.messageLbl.setText(message))
    
    def setTitle(self, title):
        """Atualiza título de forma thread-safe"""
        QTimer.singleShot(0, lambda: self.setWindowTitle(title))
        
    # Métodos estáticos para criação rápida
    @staticmethod
    def show_info(message, title="Information", parent=None):
        """Cria e exibe diálogo de informação"""
        dialog = DialogWindow(message, title, parent, DialogWindow.TYPE_INFO)
        dialog.show()
        return dialog
    
    @staticmethod
    def show_confirm(message, title="Confirmation", parent=None):
        """Cria e exibe diálogo de confirmação"""
        dialog = DialogWindow(message, title, parent, DialogWindow.TYPE_CONFIRM)
        return dialog  # Não mostra automaticamente para conectar sinais
    
    @staticmethod
    def show_loading(message="Please wait...", title="Loading", parent=None):
        """Cria e exibe diálogo de loading"""
        dialog = DialogWindow(message, title, parent, DialogWindow.TYPE_LOADING)
        dialog.show()
        return dialog


# ============================================================================
# ELEMENTOS DA UI DISPONÍVEIS:
# - self.okBtn: Botão OK (usado para TYPE_INFO)
# - self.cancelBtn: Botão Cancel/No (usado para TYPE_CONFIRM) 
# - self.confirmBtn: Botão Confirm/Yes (usado para TYPE_CONFIRM)
# - self.progressBar: Barra de progresso (usado para TYPE_LOADING)
# - self.messageLbl: Label da mensagem (usado por todos os tipos)
# ============================================================================

# ============================================================================
# EXEMPLOS DE USO
# ============================================================================

# 1. TIPO INFO - Apenas informação (usa okBtn)
# dialog = DialogWindow("File saved successfully!", "Success", parent, DialogWindow.TYPE_INFO)
# dialog.show()
# # OU usando método estático:
# DialogWindow.show_info("File saved successfully!", "Success", parent)

# 2. TIPO CONFIRM - Confirmação com Sim/Não (usa confirmBtn + cancelBtn)
# dialog = DialogWindow("Delete this file?", "Confirmation", parent, DialogWindow.TYPE_CONFIRM)
# dialog.confirmed.connect(lambda: print("User confirmed"))
# dialog.cancelled.connect(lambda: print("User cancelled"))
# dialog.exec_()
# # OU usando método estático:
# dialog = DialogWindow.show_confirm("Delete this file?", "Confirmation", parent)
# dialog.confirmed.connect(on_confirmed_callback)
# dialog.exec_()

# 3. TIPO LOADING - Barra de progresso (usa progressBar, sem botões)
# dialog = DialogWindow("Processing...", "Please Wait", parent, DialogWindow.TYPE_LOADING)
# dialog.show()
# # Atualizar progresso:
# dialog.setProgress(50)
# dialog.setMessage("Processing step 2...")
# # OU usando método estático:
# dialog = DialogWindow.show_loading("Processing...", "Please Wait", parent)

# 4. COMPATIBILIDADE - Parâmetro loading=True (antigo)
# dialog = DialogWindow("Loading...", "Wait", parent, loading=True)  # Funciona como TYPE_LOADING

