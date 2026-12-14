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
Ask for the name of a new nation or province in the scenario editor.
"""

import logging
from collections.abc import Iterable

from PySide6 import QtWidgets

logger: logging.Logger = logging.getLogger(__name__)


def ask_for_new_name(parent: QtWidgets.QWidget, title: str, existing_names: Iterable[str]) -> str | None:
    """
    Ask the user for a name until it is neither empty nor already used or the user cancels.

    Surrounding spaces are removed. Names that only differ in upper and lower case are the same. All characters are
    allowed, names like "Côte d'Ivoire" or "Austria-Hungary" are common.

    Args:
        parent: The widget that asks.
        title: Title of the dialogs.
        existing_names: The names that are already used.

    Returns:
        The name or None if the user canceled.
    """
    used_names = {name.strip().casefold() for name in existing_names}
    text = ''
    while True:
        # start with the refused text, so that it can be corrected
        text, ok = QtWidgets.QInputDialog.getText(parent, title, 'Name', QtWidgets.QLineEdit.EchoMode.Normal, text)
        if not ok:
            return None
        name = text.strip()
        if not name:
            problem = 'Please enter a name.'
        elif name.casefold() in used_names:
            problem = 'The name {} is already used.'.format(name)
        else:
            return name
        logger.debug('ask_for_new_name refused:%r', text)
        QtWidgets.QMessageBox.warning(parent, title, problem)
