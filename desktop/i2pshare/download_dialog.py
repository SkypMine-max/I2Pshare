"""
I2P Share: download a share through the I2P router's HTTP proxy
"""
import os
import re
from urllib.parse import unquote, urlsplit

import requests
from PySide6 import QtCore, QtWidgets


def free_path(folder, name):
    """A path in folder that doesn't overwrite anything"""
    name = os.path.basename(name.replace("\\", "/")).lstrip(".") or "download"
    stem, ext = os.path.splitext(name)
    path, n = os.path.join(folder, name), 1
    while os.path.exists(path):
        path, n = os.path.join(folder, f"{stem}-{n}{ext}"), n + 1
    return path


class DownloadWorker(QtCore.QThread):
    progress = QtCore.Signal(int)
    done = QtCore.Signal(str)

    def __init__(self, url, password, folder, proxies):
        super().__init__()
        self.url, self.password, self.folder = url, password, folder
        self.proxies = proxies

    def run(self):
        try:
            session = requests.Session()
            session.trust_env = False  # only ever use the I2P proxy
            with session.get(
                self.url,
                proxies=self.proxies,
                auth=("i2pshare", self.password) if self.password else None,
                stream=True,
                timeout=180,
                allow_redirects=False,
            ) as r:
                if r.status_code == 401:
                    return self.done.emit("Wrong or missing password.")
                if r.status_code != 200:
                    return self.done.emit(f"Couldn't download (error {r.status_code}).")
                found = re.search(
                    r"filename\*?=(?:UTF-8'')?\"?([^\";]+)",
                    r.headers.get("Content-Disposition", ""),
                )
                path = free_path(
                    self.folder, unquote(found.group(1)) if found else "download"
                )
                total = int(r.headers.get("Content-Length", 0))
                got = 0
                with open(path, "xb") as f:
                    for chunk in r.iter_content(65536):
                        if self.isInterruptionRequested():
                            break
                        f.write(chunk)
                        got += len(chunk)
                        if total:
                            self.progress.emit(min(100, got * 100 // total))
                if self.isInterruptionRequested() or (total and got < total):
                    os.remove(path)
                    return self.done.emit("Download didn't finish.")
                self.done.emit(f"Saved to {path}")
        except (requests.RequestException, OSError) as e:
            self.done.emit(f"Couldn't download: {e}")


class DownloadDialog(QtWidgets.QDialog):
    def __init__(self, common, parent=None):
        super().__init__(parent)
        self.common = common
        self.worker = None
        self.setWindowTitle("Download a Share")
        self.setMinimumWidth(560)

        self.url = QtWidgets.QLineEdit()
        self.url.setPlaceholderText("http://….b32.i2p")
        self.password = QtWidgets.QLineEdit()
        self.password.setPlaceholderText("Password (leave empty for public shares)")
        self.password.setEchoMode(QtWidgets.QLineEdit.EchoMode.Password)
        self.button = QtWidgets.QPushButton("Download")
        self.button.clicked.connect(self.start)
        self.bar = QtWidgets.QProgressBar()
        self.status = QtWidgets.QLabel("Files are saved to your Downloads folder.")
        self.status.setWordWrap(True)

        layout = QtWidgets.QVBoxLayout(self)
        for widget in (self.url, self.password, self.button, self.bar, self.status):
            layout.addWidget(widget)

    def start(self):
        text = self.url.text().strip()
        if "://" not in text:
            text = "http://" + text
        parts = urlsplit(text)
        if parts.scheme != "http" or not (parts.hostname or "").endswith(".i2p"):
            self.status.setText("Enter an address that ends in .i2p")
            return
        folder = os.path.expanduser("~/Downloads")
        os.makedirs(folder, exist_ok=True)
        self.button.setEnabled(False)
        self.bar.setValue(0)
        self.status.setText("Connecting… this can take a few minutes over I2P.")
        self.worker = DownloadWorker(
            f"http://{parts.netloc}/download",
            self.password.text().strip(),
            folder,
            self.common.gui.i2p.get_proxies(),
        )
        self.worker.progress.connect(self.bar.setValue)
        self.worker.done.connect(self.finished_download)
        self.worker.start()

    def finished_download(self, message):
        self.status.setText(message)
        self.button.setEnabled(True)

    def done(self, result):
        # Stop a running download before the window goes away
        if self.worker and self.worker.isRunning():
            self.worker.requestInterruption()
            self.status.setText("Canceling…")
            self.worker.wait()
        super().done(result)
