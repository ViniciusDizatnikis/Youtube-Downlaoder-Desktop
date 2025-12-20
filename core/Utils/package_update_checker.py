import subprocess
import sys
import threading
import json
from PyQt5.QtCore import QObject, pyqtSignal


class PackageUpdateChecker(QObject):
    """
    Background manager for checking and updating Python packages.
    """

    update_found = pyqtSignal(str)   # Emits name of outdated package
    finished = pyqtSignal(str)       # Emits a success message
    error = pyqtSignal(str)          # Emits an error message

    def __init__(self):
        super().__init__()

    # ============================================================
    #   Update Packages
    # ============================================================

    def update_package(self, package=None):
        """
        Updates one package or all outdated packages.
        Emits: finished, error
        """
        try:
            python_exec = sys.executable

            # Update a specific package
            if package:
                result = subprocess.run(
                    [python_exec, "-m", "pip", "install", "--upgrade", package],
                    capture_output=True,
                    text=True,
                )

                if result.returncode == 0:
                    self.finished.emit(f"Package '{package}' updated successfully!")
                else:
                    self.error.emit(
                        f"Failed to update '{package}':\n{result.stderr}"
                    )
                return

            # Update all outdated packages
            result = subprocess.run(
                [python_exec, "-m", "pip", "list", "--outdated", "--format=freeze"],
                capture_output=True,
                text=True,
            )

            outdated_list = result.stdout.strip().splitlines()

            if not outdated_list:
                self.finished.emit("No outdated packages found.")
                return

            for line in outdated_list:
                name = line.split("==")[0]
                subprocess.run([python_exec, "-m", "pip", "install", "--upgrade", name])

            self.finished.emit("All packages have been updated successfully!")

        except Exception as e:
            self.error.emit(str(e))

    # ============================================================
    #   Run Update in Background (UI-safe)
    # ============================================================

    def update_in_background(self, package=None):
        """
        Runs package updating in a background thread.
        """
        thread = threading.Thread(
            target=self.update_package, args=(package,), daemon=True
        )
        thread.start()
        return thread

    # ============================================================
    #   Check Functions (No Signal Emission)
    # ============================================================

    def check_updates(self, package=None):
        """
        Returns list of outdated packages or checks a specific one.
        """

        python_exec = sys.executable

        result = subprocess.run(
            [python_exec, "-m", "pip", "list", "--outdated", "--format=json"],
            capture_output=True,
            text=True,
        )

        try:
            data = json.loads(result.stdout)
        except:
            data = []

        if package:
            for item in data:
                if item["name"].lower() == package.lower():
                    self.update_found.emit(package)
                    return True
            return False

        return data

    @staticmethod
    def list_packages():
        """
        Prints all installed packages.
        """
        python_exec = sys.executable

        result = subprocess.run(
            [python_exec, "-m", "pip", "list", "--format=columns"],
            capture_output=True,
            text=True,
        )
        print(result.stdout)

    # ============================================================
    #   Background Check
    # ============================================================

    def check_in_background(self, mode, package=None):
        """
        mode = "updates" or "list"
        """

        def wrapper():
            try:
                if mode == "updates":
                    self.check_updates(package)
                elif mode == "list":
                    self.list_packages()
            except Exception as e:
                self.error.emit(str(e))

        thread = threading.Thread(target=wrapper, daemon=True)
        thread.start()
        return thread
