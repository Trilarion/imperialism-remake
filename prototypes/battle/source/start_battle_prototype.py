"""

"""

import PySide6.QtWidgets as QtWidgets


class MainWindow(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Battle Prototype')


app = QtWidgets.QApplication([])

window = MainWindow()
window.show()

app.exec()
