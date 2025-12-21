from PyQt5 import uic
from PyQt5.QtWidgets import QDialog
from PyQt5.QtGui import QPixmap, QIcon
from core.utils import cut_photo_user

class PhotoUserWindow(QDialog):
    def __init__(self, parent=None, photo_path=None, message=None):

        super(PhotoUserWindow, self).__init__(parent)

        self.ui = uic.loadUi("./ui/photo_User_Window.ui", self)

        self.configWindow()

        self.set_infos(photo_path, message)

    def set_infos(self, photo_path, message):
        if not photo_path or not message:
            return
        
        pixmap = QPixmap(photo_path)

        # aplica a função utilitária
        final_pixmap = cut_photo_user(pixmap, self.userPhoto.width(), self.userPhoto.height())
        self.userPhoto.setPixmap(final_pixmap)
        self.message.setText(message)

    def configWindow(self):
        self.setWindowTitle("Profile Photo")
        self.setWindowIcon(QIcon("./assets/icons/logo.png"))
        self.minimumSize = (440, 510)
        self.maximumSize = (440, 510)
        self.resize(440, 510)
