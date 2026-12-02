# Imperialism remake
# Copyright (C) The remake team
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>

"""
Non-specific independent helper functions. Do not depend on any other part of the project except on package lib
and base.constants and is specifically used by the project.
"""

from PyQt5 import QtGui, QtCore

from imperialism_remake.base import constants
from imperialism_remake.lib import utils


def load_ui_icon(name):
    """
    Loads an ui icon from a base icon path.

    :param name:
    :return:
    """
    file_name = constants.extend(constants.GRAPHICS_UI_FOLDER, name)
    return QtGui.QIcon(file_name)


def find_unused_resources():
    """
    Report on unused resources.
    """
    pass  # TODO not implemented yet


# singleton options dictionary (we only need one throughout the application)
options = {}


def load_options(file_name):
    """
    Load options from a JSON file and apply some conversions like changing the main window bounding rectangle
    from list to QtCore.QRect.

    :param file_name:
    """
    global options
    options = utils.read_as_yaml(file_name)

    # if for some reason no dict, replace by an empty dict
    if type(options) is not dict:
        options = {}

    # convert keys to options
    options = {}

    # delete entries that are not in Constants.Options
    remove = [o for o in options.keys() if o not in constants.Options]
    for o in remove:
        del options[o]

    # copy values that are in Constants.Options but not here
    for option in constants.Options:
        if option not in options and hasattr(option, 'default'):
            options[option] = option.default


def get_option(option):
    """
    For an option (OptionEnum in Constants), returns the entry in the options dictionary stored here.

    :param option:
    :return:
    """

    return options[option]


def set_option(option, value):
    """
    For an option (OptionEnum in Constants), sets the entry of the options dictionary store here to a certain value.

    :param option:
    :param value:
    """

    options[option] = value


def save_options(file_name):
    """
    Saves the options into a file

    :param file_name:
    """

    # convert
    global options
    options = {k.name: v for k, v in options.items()}
    for opt in ('MAINWINDOW_BOUNDS', ):
        if opt in options:
            options[opt] = convert_for_yaml(options[opt])

    # write to file
    utils.write_as_yaml(file_name, options)


def convert_for_yaml(o):
    """

    """
    if type(o) == QtCore.QRect:
        return '{}, {}, {}, {}'.format(o.x(), o.y(), o.width(), o.height())

