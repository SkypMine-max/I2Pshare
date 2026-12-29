"""
I2P Share: the first screen, which connects to the local I2P router
"""
from PySide6 import QtCore, QtGui, QtWidgets
from i2pshare_cli.i2p import I2PError


class ConnectDialog(QtWidgets.QDialog):
    def __init__(self, common):
        super().__init__()
        self.common = common
        self.setWindowTitle("I2P Share")
        self.setMinimumSize(900, 440)
        self.setStyleSheet("QDialog { background: #363636; } QLabel, QCheckBox { color: white; }")

        logo = QtWidgets.QLabel()
        logo.setPixmap(
            QtGui.QPixmap(
                common.gui.get_resource_path(
                    f"images/dark_logo_text.png"
                )
            )
        )
        text = QtWidgets.QLabel("I2P Share relies on the volunteer-operated I2P network.")
        text.setWordWrap(True)
        self.auto = QtWidgets.QCheckBox("Auto-connect to I2P")
        self.auto.setChecked(bool(common.settings.get("auto_connect")))
        self.error = QtWidgets.QLabel()
        self.error.setWordWrap(True)
        button = QtWidgets.QPushButton("Connect to I2P")
        button.setStyleSheet(
            "background-color: #5fa416; color: white; padding: 10px; border-radius: 6px;"
        )
        button.clicked.connect(self.try_connect)
        console = QtWidgets.QPushButton("Open I2P Router Console")
        console.setFlat(True)
        console.setStyleSheet("color: #3f8fd8; border: none; padding: 10px;")
        console.clicked.connect(
            lambda: QtGui.QDesktopServices.openUrl(
                QtCore.QUrl("http://127.0.0.1:7070/")
            )
        )

        buttons = QtWidgets.QHBoxLayout()
        buttons.addWidget(button)
        buttons.addWidget(console)
        buttons.addStretch()

        left = QtWidgets.QVBoxLayout()
        left.setSpacing(20)
        left.addStretch()
        for widget in (logo, text, self.auto):
            left.addWidget(widget)
        left.addLayout(buttons)
        left.addWidget(self.error)
        left.addStretch()

        ship = QtWidgets.QLabel()
        ship.setPixmap(
            QtGui.QPixmap(
                common.gui.get_resource_path("images/i2p-connect-ship.png")
            ).scaledToHeight(400, QtCore.Qt.TransformationMode.SmoothTransformation)
        )

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(36, 30, 36, 0)
        layout.addLayout(left, 1)
        layout.addWidget(ship, 0, QtCore.Qt.AlignmentFlag.AlignBottom)

    def try_connect(self):
        try:
            self.common.gui.i2p.connect(connect_timeout=30)
        except I2PError as e:
            self.error.setText(str(e))
            return
        self.common.settings.set("auto_connect", self.auto.isChecked())
        self.common.settings.save()
        self.accept()
