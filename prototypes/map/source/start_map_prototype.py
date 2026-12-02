"""

"""

import PySide6.QtWidgets as QtWidgets


class MainWindow(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Trade Prototype')


app = QtWidgets.QApplication([])

window = MainWindow()
window.show()

app.exec()
