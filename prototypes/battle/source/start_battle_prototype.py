"""

Launch the battle prototype.

Copyright (c) 2026 The Imperialism Remake team
"""

import PySide6.QtWidgets as QtWidgets


class MainWindow(QtWidgets.QWidget):
    """
    Represent main window.
    """
    def __init__(self) -> None:
        """
        Initialize the instance.
        """
        super().__init__()
        self.setWindowTitle('Battle Prototype')


app = QtWidgets.QApplication([])

window = MainWindow()
window.show()

app.exec()
