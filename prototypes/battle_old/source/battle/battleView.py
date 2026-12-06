# Imperialism remake
# Copyright (c) 2026 The Imperialism Remake team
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

"""
Provide battle view functionality.
"""

import math

from PySide6 import QtCore
from PySide6 import QtGui
from PySide6 import QtWidgets
from prototypes.battle.source.base import constants


class MainBattleWindow(QtWidgets.QMainWindow):
    """
    Represent main battle window.
    """
    def __init__(self, config, parent=None) -> None:
        """
        Initialize the instance.

        Args:
            config: Value used for config.
            parent: Value used for parent.
        """
        super(MainBattleWindow, self).__init__(parent)
        self.config = config

    def resizeEvent(self, evt=None) -> None:
        """
        Handle the resize event.

        Args:
            evt: Value used for evt.
        """
        self.ui.resize_event()

    def show(self) -> None:
        """
        Perform the show operation.
        """
        if self.config is None:
            self.showMaximized()
        elif self.config.show_fullscreen():
            self.showFullScreen()
        elif self.config.maximize():
            self.showMaximized()
        else:
            self.resize(self.config.get_resolution_qsize())
            self.showNormal()
        self.resizeEvent()

    def closeEvent(self, event) -> None:
        # noinspection PyTypeChecker,PyCallByClass
        """
        Handle the close event.

        Args:
            event: Event handled by this method.
        """
        result = QtWidgets.QMessageBox.question(self,
                                      self.config.get_text('exit.window.title'),
                                      self.config.get_text('exit.window.content'),
                                      QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No)
        if result == QtWidgets.QMessageBox.No:
            event.ignore()


class MainQGraphicsScene(QtWidgets.QGraphicsScene):
    """
    Represent main q graphics scene.
    """
    def __init__(self) -> None:
        """
        Initialize the instance.
        """
        self.battle_view = None
        super().__init__()

    def mousePressEvent(self, event) -> None:
        """
        Handle the mouse press event.

        Args:
            event: Event handled by this method.
        """
        position = QtCore.QPointF(event.scenePos())
        if self.battle_view is not None:
            x, y = self.battle_view.map.position_to_grid_position(position)
            if x >= 0 and y >= 0:
                print('TODO mouse click on grid ' + str(x) + ';' + str(y))

    def set_battle_view(self, battle_view) -> None:
        """
        Set battle view.

        Args:
            battle_view: Value used for battle view.
        """
        self.battle_view = battle_view


class BattleView(QtCore.QObject):
    """
    Represent battle view.
    """
    def __init__(self, battle_window, parent=None) -> None:
        """
        Initialize the instance.

        Args:
            battle_window: Value used for battle window.
            parent: Value used for parent.
        """
        super().__init__(parent)
        self.battle_window = battle_window  # MainBattleWindow container_widget

        if len(self.battle_window.config.errors) != 0:
            # noinspection PyArgumentList
            QtWidgets.QMessageBox.critical(battle_window, 'Configuration Error', self.battle_window.config.get_error_str())
            exit(-1)

        # main elements
        self.central_widget = QtWidgets.QWidget(self.battle_window)
        self.grid_layout = QtWidgets.QGridLayout(self.central_widget)

        # misc side elements
        self.graphics_view_coat_of_arm = CustomScene()
        self.graphics_view_current_unit = CustomScene()
        self.graphics_view_targeted_unit = CustomScene()

        for button in self.graphics_view_coat_of_arm, self.graphics_view_current_unit, self.graphics_view_targeted_unit:
            button.enter_functions.append(self.set_label_hint)
            button.leave_functions.append(self.clear_label_hint)

        # buttons
        self.auto_combat_button = CustomButton(self.central_widget)
        self.help_button = CustomButton(self.central_widget)
        self.retreat_button = CustomButton(self.central_widget)
        self.end_unit_turn_button = CustomButton(self.central_widget)
        self.next_target_button = CustomButton(self.central_widget)

        for button in self.auto_combat_button, self.help_button, self.retreat_button, self.next_target_button, self.end_unit_turn_button:
            button.enter_functions.append(self.set_label_hint)
            button.leave_functions.append(self.clear_label_hint)
            button.click_functions.append(self.click_button)

        # info containers
        self.date_label = QtWidgets.QLabel(self.central_widget)  # display current turn in battle
        self.hint_label = QtWidgets.QLabel(self.central_widget)  # display hint when hovering over an element

        # the actual battle scene
        self.main_scene = MainQGraphicsScene()
        self.graphics_view_main = QtWidgets.QGraphicsView(self.main_scene)
        self.grid_layout.addWidget(self.graphics_view_main, 1, 0, 12, 1)

    def setup_ui(self) -> None:
        """
        Perform the setup ui operation.
        """
        self.battle_window.setWindowTitle(
            self.battle_window.config.get_text('battle.window.title') + ' v' + str(self.battle_window.config.version))
        background = self.battle_window.config.theme_selected.get_background_pixmap()
        palette = QtGui.QPalette()
        palette.setBrush(QtGui.QPalette.Background, QtGui.QBrush(background))
        self.battle_window.setMinimumSize(constants.get_min_resolution_qsize())
        self.battle_window.setAutoFillBackground(True)
        self.grid_layout.setVerticalSpacing(0)

        self.setup_hint_label()  # labels
        self.setup_turn_label()  # labels
        self.setup_space()  # space item

        self.setup_help_button()  # help Push Button
        self.setup_next_target_button()  # next Target Button
        self.setup_end_unit_button()  # end Unit Button
        self.setup_retreat_button()  # retreat Button
        self.setup_auto_combat_button()  # automatic battle button

        self.setup_targeted_unit_view()  # targeted Unit view
        self.setup_current_unit_view()  # current Unit View
        self.setup_coat_of_arms_view()  # coat of Arm view

        self.setup_map()  # main view
        self.battle_window.setPalette(palette)
        self.battle_window.setCentralWidget(self.central_widget)

        # noinspection PyArgumentList
        QtCore.QMetaObject.connectSlotsByName(self.battle_window)

    def setup_map(self) -> None:
        """
        Perform the setup map operation.
        """
        self.main_scene = MainQGraphicsScene()
        self.graphics_view_main.setScene(self.main_scene)
        self.main_scene.set_battle_view(self.battle_view)
        width = 2 * self.graphics_view_main.height() / math.sqrt(3)
        height = self.graphics_view_main.height()
        if width > self.graphics_view_main.width():
            width = self.graphics_view_main.width()
            height = self.graphics_view_main.width() * math.sqrt(3) / 2
        item = self.main_scene.addRect(0, 0, width - 15, height - 15)
        item.hide()
        self.battle_view.draw_battle_map(self.main_scene)

    def resize_event(self) -> None:
        """
        Handle the resize event.
        """
        self.setup_map()

    # misc elements
    def setup_hint_label(self) -> None:
        """
        Perform the setup hint label operation.
        """
        size_policy = constants.default_size_policy(self.hint_label, QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Fixed)
        self.hint_label.setSizePolicy(size_policy)
        self.hint_label.setFont(constants.default_font())
        self.hint_label.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignTrailing | QtCore.Qt.AlignVCenter)
        self.grid_layout.addWidget(self.hint_label, 0, 0, 1, 1)

    def setup_turn_label(self) -> None:
        """
        Perform the setup turn label operation.
        """
        size_policy = constants.default_size_policy(self.date_label, QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Fixed)
        self.date_label.setSizePolicy(size_policy)
        self.date_label.setFont(constants.default_font())
        self.date_label.setText('Turn ' + str(self.battle_view.turn))
        self.date_label.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        self.grid_layout.addWidget(self.date_label, 0, 0, 1, 1)

    def setup_space(self) -> None:
        # space between help Button and flag view
        """
        Perform the setup space operation.
        """
        spacer_item = QtWidgets.QSpacerItem(20, 10, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.MinimumExpanding)
        self.grid_layout.addItem(spacer_item, 2, 1, 1, 1)
        # space between flag view and next target Button
        spacer_item1 = QtWidgets.QSpacerItem(20, 10, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.MinimumExpanding)
        self.grid_layout.addItem(spacer_item1, 4, 1, 1, 1)
        # space between retreat Button and targeted unit view
        spacer_item2 = QtWidgets.QSpacerItem(20, 10, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Fixed)
        self.grid_layout.addItem(spacer_item2, 8, 1, 1, 1)
        # space between current unit view and auto Button
        spacer_item3 = QtWidgets.QSpacerItem(20, 10, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.MinimumExpanding)
        self.grid_layout.addItem(spacer_item3, 11, 1, 1, 1)

    def setup_coat_of_arms_view(self) -> None:
        """
        Perform the setup coat of arms view operation.
        """
        size = QtCore.QSize(90, 120)
        self.battle_view.draw_coat_of_arms(self.graphics_view_coat_of_arm.scene(), size)
        self.graphics_view_coat_of_arm.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        size_policy = constants.default_size_policy(self.graphics_view_coat_of_arm, QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        self.graphics_view_coat_of_arm.setSizePolicy(size_policy)
        self.graphics_view_coat_of_arm.setMinimumSize(size)
        self.graphics_view_coat_of_arm.setMaximumSize(size)
        self.graphics_view_coat_of_arm.setStyleSheet("border-style: none;background: transparent")
        self.graphics_view_coat_of_arm.setCacheMode(QtWidgets.QGraphicsView.CacheBackground)
        self.grid_layout.addWidget(self.graphics_view_coat_of_arm, 3, 1, 1, 1)

    # unit views
    def setup_targeted_unit_view(self) -> None:
        """
        Perform the setup targeted unit view operation.
        """
        size = QtCore.QSize(60, 60)
        army = self.get_computer_army()
        defending = (army == self.battle_view.defender)
        self.battle_view.draw_targetted_unit(defending, self.graphics_view_targeted_unit.scene(), size)
        size_policy = constants.default_size_policy(self.graphics_view_targeted_unit, QtWidgets.QSizePolicy.Fixed,
                                                    QtWidgets.QSizePolicy.Fixed)
        self.graphics_view_targeted_unit.setSizePolicy(size_policy)
        self.graphics_view_targeted_unit.setMinimumSize(size)
        self.graphics_view_targeted_unit.setMaximumSize(size)
        self.grid_layout.addWidget(self.graphics_view_targeted_unit, 9, 1, 1, 1, QtCore.Qt.AlignCenter)

    def setup_current_unit_view(self) -> None:
        """
        Perform the setup current unit view operation.
        """
        size = QtCore.QSize(60, 60)
        army = self.get_human_army()
        defending = (army == self.battle_view.defender)
        self.battle_view.draw_current_unit(defending, self.graphics_view_current_unit.scene(), size)
        size_policy = constants.default_size_policy(self.graphics_view_current_unit, QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        self.graphics_view_current_unit.setSizePolicy(size_policy)
        self.graphics_view_current_unit.setMinimumSize(size)
        self.graphics_view_current_unit.setMaximumSize(size)
        self.grid_layout.addWidget(self.graphics_view_current_unit, 10, 1, 1, 1, QtCore.Qt.AlignCenter)

    def get_human_army(self):
        """
        Return human army.

        Returns:
            Result produced by this operation.
        """
        if self.battle_view.attacker.nation.computer:
            return self.battle_view.defender
        return self.battle_view.attacker

    def get_computer_army(self):
        """
        Return computer army.

        Returns:
            Result produced by this operation.
        """
        if self.battle_view.attacker.nation.computer:
            return self.battle_view.attacker
        return self.battle_view.defender

    # buttons
    def setup_next_target_button(self) -> None:
        """
        Perform the setup next target button operation.
        """
        size_policy = constants.default_size_policy(self.next_target_button, QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        self.next_target_button.setSizePolicy(size_policy)
        self.next_target_button.setMinimumSize(QtCore.QSize(45, 45))
        self.next_target_button.setMaximumSize(QtCore.QSize(45, 45))
        self.next_target_button.setText("")
        icon = QtGui.QIcon()
        icon.addPixmap(QtGui.QPixmap(self.battle_window.config.theme_selected.get_target_button_pixmap()), QtGui.QIcon.Normal,
                       QtGui.QIcon.Off)
        self.next_target_button.setIcon(icon)
        self.next_target_button.setIconSize(QtCore.QSize(40, 40))
        self.grid_layout.addWidget(self.next_target_button, 5, 1, 1, 1, QtCore.Qt.AlignCenter)

    def setup_end_unit_button(self) -> None:
        """
        Perform the setup end unit button operation.
        """
        size_policy = constants.default_size_policy(self.end_unit_turn_button, QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        self.end_unit_turn_button.setSizePolicy(size_policy)
        self.end_unit_turn_button.setMinimumSize(QtCore.QSize(45, 45))
        self.end_unit_turn_button.setMaximumSize(QtCore.QSize(45, 45))
        self.end_unit_turn_button.setText("")
        icon1 = QtGui.QIcon()
        icon1.addPixmap(self.battle_window.config.theme_selected.get_end_button_pixmap(), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        self.end_unit_turn_button.setIcon(icon1)
        self.end_unit_turn_button.setIconSize(QtCore.QSize(40, 40))
        self.grid_layout.addWidget(self.end_unit_turn_button, 6, 1, 1, 1, QtCore.Qt.AlignCenter)

    def setup_retreat_button(self) -> None:
        """
        Perform the setup retreat button operation.
        """
        size_policy = constants.default_size_policy(self.retreat_button, QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        self.retreat_button.setSizePolicy(size_policy)
        self.retreat_button.setMinimumSize(QtCore.QSize(45, 45))
        self.retreat_button.setMaximumSize(QtCore.QSize(45, 45))
        self.retreat_button.setToolTip("")
        self.retreat_button.setWhatsThis("")
        self.retreat_button.setText("")
        icon2 = QtGui.QIcon()
        icon2.addPixmap(QtGui.QPixmap(self.battle_window.config.theme_selected.get_retreat_button_pixmap()), QtGui.QIcon.Normal,
                        QtGui.QIcon.Off)
        self.retreat_button.setIcon(icon2)
        self.retreat_button.setIconSize(QtCore.QSize(42, 40))
        self.grid_layout.addWidget(self.retreat_button, 7, 1, 1, 1, QtCore.Qt.AlignCenter)

    def setup_help_button(self) -> None:
        """
        Perform the setup help button operation.
        """
        size_policy = constants.default_size_policy(self.help_button, QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        self.help_button.setSizePolicy(size_policy)
        self.help_button.setMinimumSize(QtCore.QSize(80, 80))
        self.help_button.setMaximumSize(QtCore.QSize(80, 80))
        self.help_button.setText("")
        icon3 = QtGui.QIcon()
        icon3.addPixmap(QtGui.QPixmap(self.battle_window.config.theme_selected.get_help_button_pixmap()), QtGui.QIcon.Normal,
                        QtGui.QIcon.Off)
        self.help_button.setIcon(icon3)
        self.help_button.setIconSize(QtCore.QSize(75, 75))
        self.grid_layout.addWidget(self.help_button, 0, 1, 2, 1)

    def setup_auto_combat_button(self) -> None:
        """
        Perform the setup auto combat button operation.
        """
        size_policy = constants.default_size_policy(self.auto_combat_button, QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        self.auto_combat_button.setSizePolicy(size_policy)
        self.auto_combat_button.setMinimumSize(QtCore.QSize(90, 90))
        self.auto_combat_button.setMaximumSize(QtCore.QSize(90, 90))
        self.auto_combat_button.setText("")
        icon4 = QtGui.QIcon()
        icon4.addPixmap(QtGui.QPixmap(self.battle_window.config.theme_selected.get_autocombat_button_pixmap()), QtGui.QIcon.Normal,
                        QtGui.QIcon.Off)
        self.auto_combat_button.setIcon(icon4)
        self.auto_combat_button.setIconSize(QtCore.QSize(80, 80))
        self.grid_layout.addWidget(self.auto_combat_button, 12, 1, 1, 1)

    # element interactions
    def clear_label_hint(self, generic_element) -> None:
        """
        Perform the clear label hint operation.

        Args:
            generic_element: Value used for generic element.
        """
        self.hint_label.setText('')

    def set_label_hint(self, generic_element) -> None:
        """
        Set label hint.

        Args:
            generic_element: Value used for generic element.
        """
        text = ''
        if generic_element in self.battle_view.map.fields:
            # TODO - not hooked up
            text = str(generic_element)
        elif generic_element == self.graphics_view_current_unit:
            text = str(self.battle_view.currentUnit)
        elif generic_element == self.graphics_view_targeted_unit:
            text = str(self.battle_view.targettedUnit)
        elif generic_element == self.auto_combat_button:
            text = self.battle_window.config.get_text('auto.play.label')
        elif generic_element == self.help_button:
            text = self.battle_window.config.get_text('help.tacticalbattle.label')
        elif generic_element == self.retreat_button:
            text = self.battle_window.config.get_text('retreat.all.label')
        elif generic_element == self.end_unit_turn_button:
            text = self.battle_window.config.get_text('end.unit.label')
        elif generic_element == self.next_target_button:
            text = self.battle_window.config.get_text('next.target.label')
        if text != '':
            self.hint_label.setText(text)

    def click_button(self, button_element) -> None:
        """
        Perform the click button operation.

        Args:
            button_element: Value used for button element.
        """
        if button_element == self.auto_combat_button:
            self.battle_view.autoCombat = True
        elif button_element == self.help_button:
            print('click helpButton')
        elif button_element == self.retreat_button:
            self.get_human_army().retreat = True
        elif button_element == self.end_unit_turn_button:
            print('click endUnitTurnButton')
        elif button_element == self.next_target_button:
            print('click nextTargetButton')


class CustomScene(QtWidgets.QGraphicsView):
    """
    Represent custom scene.
    """
    enter_functions = []
    leave_functions = []

    def __init__(self) -> None:
        """
        Initialize the instance.
        """
        super().__init__(QtWidgets.QGraphicsScene())

    def enterEvent(self, event) -> None:
        """
        Handle the enter event.

        Args:
            event: Event handled by this method.
        """
        for f in self.enter_functions:
            f(self)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        """
        Handle the leave event.

        Args:
            event: Event handled by this method.
        """
        for f in self.leave_functions:
            f(self)
        super().leaveEvent(event)


class CustomButton(QtWidgets.QPushButton):
    """
    Represent custom button.
    """
    enter_functions = []
    leave_functions = []
    click_functions = []

    def __init__(self, *__args) -> None:
        """
        Initialize the instance.

        Args:
            *__args: Value used for args.
        """
        super().__init__(*__args)
        # noinspection PyUnresolvedReferences
        super().clicked.connect(self.click)

    def enterEvent(self, event) -> None:
        """
        Handle the enter event.

        Args:
            event: Event handled by this method.
        """
        for f in self.enter_functions:
            f(self)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        """
        Handle the leave event.

        Args:
            event: Event handled by this method.
        """
        for f in self.leave_functions:
            f(self)
        super().leaveEvent(event)

    def click(self) -> None:
        """
        Perform the click operation.
        """
        for f in self.click_functions:
            f(self)
