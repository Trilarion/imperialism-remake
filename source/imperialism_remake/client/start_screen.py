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
The start screen: a picture with items that open the other screens.
"""

import logging

import pydantic
from PySide6 import QtCore, QtGui, QtWidgets

from imperialism_remake.config import paths, version
from imperialism_remake.lib.common import json_files
from imperialism_remake.lib.gui import layouts
from imperialism_remake.lib.gui.described_pixmap_item import DescribedPixmapItem

logger: logging.Logger = logging.getLogger(__name__)


class StartScreenAction(pydantic.BaseModel):
    """
    One interactive item on the start screen.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    overlay: str
    offset: tuple[int, int]
    label: str


class StartScreenMap(pydantic.RootModel[dict[str, StartScreenAction]]):
    """
    Validated map of start-screen action names to their display metadata.
    """


def create_start_screen_widget(actions):
    """
    Creates the start screen.

    Args:
        actions: Value used for actions.

    Returns:
        Result produced by this operation.

    Raises:
        RuntimeError: Raised when the operation cannot complete.
    """
    logger.debug('create_start_screen_widget actions:%s', actions)

    screen = QtWidgets.QWidget()
    screen.setAttribute(QtCore.Qt.WidgetAttribute.WA_StyledBackground, True)
    screen.setProperty('background', 'black')

    layout = layouts.RelativeLayout(screen)

    path = paths.extend(paths.GRAPHICS_UI_FOLDER, 'start.background.jpg')
    start_image = QtGui.QPixmap(path)
    start_image_item = QtWidgets.QGraphicsPixmapItem(start_image)
    start_image_item.setZValue(1)

    scene = QtWidgets.QGraphicsScene(screen)
    scene.addItem(start_image_item)

    view = QtWidgets.QGraphicsView(scene)
    view.resize(start_image.size())
    view.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    view.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    view.setSceneRect(0, 0, start_image.width(), start_image.height())
    view.layout_constraint = layouts.RelativeLayoutConstraint().center_horizontal() \
        .center_vertical()
    layout.addWidget(view)

    subtitle = QtWidgets.QLabel('')
    # the dark backdrop keeps the text readable where the subtitle overlaps the start image
    subtitle.setStyleSheet('background-color: rgba(0, 0, 0, 160); padding: 2px 10px;')
    subtitle.resize(0, 0)
    subtitle.hide()
    # below the start image, on screens only 768 px high the layout moves it up over the lower edge of the image
    subtitle.layout_constraint = layouts.RelativeLayoutConstraint(
        (0.5, -0.5, 0), (0.5, -0.5, start_image.height() / 2 + 20))
    layout.addWidget(subtitle)

    def show_subtitle(text: str) -> None:
        """
        Shows the description of the hovered map item below the start image.

        Args:
            text: Description to show, empty to clear the subtitle.
        """
        subtitle.setText('<font color=#ffffff size=6>{}</font>'.format(text) if text else '')
        # the relative layout does not resize widgets, so the label has to fit itself to the new text
        subtitle.adjustSize()
        # hidden while empty, otherwise the padding would show an empty backdrop
        subtitle.setVisible(bool(text))

    image_map_file = paths.START_SCREEN_MAP_FILE
    image_map = StartScreenMap.model_validate(
        json_files.read_as_json(image_map_file)
    ).root

    # security check, they have to be the same
    if actions.keys() != image_map.keys():
        raise RuntimeError('Start screen hot map info file ({}) corrupt.'
                           .format(image_map_file))

    frame_pen = QtGui.QPen(QtGui.QBrush(QtGui.QColor(255, 255, 255, 64)), 6)
    for k, v in image_map.items():
        # add action from our predefined action dictionary
        pixmap = QtGui.QPixmap(paths.extend(paths.GRAPHICS_UI_FOLDER, v.overlay))
        map_item = DescribedPixmapItem(scene, pixmap, description=v.label)
        map_item.description_change.connect(show_subtitle)
        map_item.item.setZValue(3)
        offset = v.offset
        map_item.item.setOffset(QtCore.QPointF(offset[0], offset[1]))
        map_item.item.signaller.clicked.connect(actions[k])

        frame_path = QtGui.QPainterPath()
        frame_path.addRect(map_item.item.boundingRect())
        frame_item = scene.addPath(frame_path, frame_pen)
        frame_item.setZValue(4)
        scene.addItem(map_item.item)

    version_label = QtWidgets.QLabel('<font color=#ffffff>{}</font>'
                                     .format(version.VERSION))
    version_label.resize(version_label.sizeHint())
    version_label.layout_constraint = layouts.RelativeLayoutConstraint().east(20).south(20)
    layout.addWidget(version_label)

    return screen
