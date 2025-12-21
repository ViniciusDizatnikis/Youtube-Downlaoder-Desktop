from PyQt5.QtWidgets import QApplication
import sys
from core.Main.main_Window import MainWindow




if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
