import pythoncom
import wmi
import threading
import time
from PyQt5.QtCore import QObject, pyqtSignal

class PendriveDetector(QObject):
    connected = pyqtSignal(str, str)  # drive letter, volume name
    removed = pyqtSignal(str, str)    # drive letter, volume name

    def __init__(self, interval=1.0):
        super().__init__()
        self.interval = interval
        self._running = False
        self._known_drives = set()

    def _get_current_usb_drives(self):
        pythoncom.CoInitialize()
        c = wmi.WMI()
        drives = {}
        for disk in c.Win32_LogicalDisk(DriveType=2):  # 2 = Removable
            drives[disk.DeviceID] = disk.VolumeName
        pythoncom.CoUninitialize()
        return drives

    def _monitor(self):
        pythoncom.CoInitialize()
        while self._running:
            try:
                current = self._get_current_usb_drives()
                current_set = set(current.keys())

                # Detectar adições
                added = current_set - self._known_drives
                for drive in added:
                    self.connected.emit(drive, current[drive])

                # Detectar remoções
                removed = self._known_drives - current_set
                for drive in removed:
                    self.removed.emit(drive, None)

                self._known_drives = current_set
                time.sleep(self.interval)
            except Exception as e:
                print("Erro no monitor USB:", e)
        pythoncom.CoUninitialize()

    def start(self):
        if self._running:
            return  
        
        self._running = True
        self._thread = threading.Thread(target=self._monitor, daemon=True)
        self._thread.start()


    def stop(self):
        self._running = False
        
    def is_running(self):
        return self._running
