"""
Provide land battle result view functionality.

Copyright (c) 2026 The Imperialism Remake team
"""

#!/usr/bin/python3
# Imperialism remake
# Copyright (C) The remake team
#
# this program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# this program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>

import os

from PySide6 import QtCore
from PySide6 import QtGui
from PySide6 import QtWidgets
from prototypes.battle.source.config.config import Config

CONFIG_FILE = os.path.join('prototypes', 'battle', 'data', 'config.ini')


class LandBattleResultView(QtWidgets.QWidget):
    """
    Class LandBattle
    """

    def __init__(self, conf, defeat) -> None:
        """
        Initialize the instance.

        Args:
            conf: Value used for conf.
            defeat: Value used for defeat.
        """
        self.config = conf
        super().__init__()
        self.setWindowTitle(conf.get_text('victory'))
        self.setFixedSize(QtCore.QSize(640, 480))
        self.setWindowFlags(QtCore.Qt.WindowStaysOnTopHint | QtCore.Qt.WindowTitleHint | QtCore.Qt.FramelessWindowHint)
        button = QtWidgets.QPushButton(conf.get_text('close'), self)
        button.setCheckable(True)
        button.setFixedSize(QtCore.QSize(640, 30))
        button.move(0, 450)
        # noinspection PyUnresolvedReferences
        button.clicked.connect(self.close)
        result_output = QtWidgets.QTextEdit(self)
        result_output.setReadOnly(True)
        result_output.setFixedSize(QtCore.QSize(640, 200))
        result_output.move(0, 250)
        result_output.setLineWrapMode(QtWidgets.QTextEdit.NoWrap)
        result_output.insertHtml(self.generate_result_text())
        gview = QtWidgets.QGraphicsView(self)
        scene = QtWidgets.QGraphicsScene()
        if defeat:
            img = conf.theme_selected.get_defeat_pixmap()
            text = conf.get_text('defeat')
        else:
            img = conf.theme_selected.get_victory_pixmap()
            text = conf.get_text('victory')
        scene.addPixmap(img.scaled(QtCore.QSize(640, 220)))
        gview.move(0, 30)
        gview.setScene(scene)
        label_title = QtWidgets.QLabel(self)
        label_title.setText(text)
        label_title.setFixedSize(QtCore.QSize(640, 30))
        label_title.setAlignment(QtCore.Qt.AlignCenter)
        label_title.setFont(self.get_font_title())

    @staticmethod
    def get_font_title():
        """
        Return font title.

        Returns:
            Result produced by this operation.
        """
        font = QtGui.QFont()
        font.setPointSize(15)
        font.setWeight(75)
        font.setBold(True)
        return font

    @staticmethod
    def generate_result_text() -> str:
        """
        Perform the generate result text operation.

        Returns:
            Result produced by this operation.
        """
        return '<center><h1>TODO</h1><br/><h2>TODO</h2>TODO</center>'

    def closeEvent(self, event) -> None:
        """
        Handle the close event.

        Args:
            event: Event handled by this method.
        """
        event.ignore()

    def close(self) -> None:
        """
        Perform the close operation.
        """
        self.close()


if __name__ == '__main__':
    app = QtWidgets.QApplication([])
    config = Config(CONFIG_FILE)
    rst = LandBattleResultView(config, False)
    rst.show()
    app.exec()
