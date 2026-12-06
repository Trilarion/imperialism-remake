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
Tests that every Python file in the repository starts with the license header.
"""

import pathlib
import re

REPOSITORY_ROOT = pathlib.Path(__file__).resolve().parents[2]
EXCLUDED_DIRECTORY_NAMES = frozenset({'build', 'dist', '__pycache__', 'venv'})
COPYRIGHT_LINE = re.compile(r'# Copyright \(c\) \d{4} The Imperialism Remake team')
# Each entry is either an exact line or a compiled pattern for the copyright line.
HEADER_LINES: tuple[str | re.Pattern[str], ...] = (
    '# Imperialism remake',
    COPYRIGHT_LINE,
    '#',
    '# this program is free software: you can redistribute it and/or modify',
    '# it under the terms of the GNU General Public License as published by',
    '# the Free Software Foundation, either version 3 of the License, or',
    '# (at your option) any later version.',
    '#',
    '# this program is distributed in the hope that it will be useful,',
    '# but WITHOUT ANY WARRANTY; without even the implied warranty of',
    '# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the',
    '# GNU General Public License for more details.',
    '#',
    '# You should have received a copy of the GNU General Public License',
    '# along with this program.  If not, see <http://www.gnu.org/licenses/>',
)


def _python_files(root: pathlib.Path) -> list[pathlib.Path]:
    """
    List the Python files of the repository, skipping VCS, cache and build folders.

    Args:
        root: Repository root directory to search.

    Returns:
        Sorted paths of all `.py` files outside excluded directories.
    """
    files = []
    for path in root.rglob('*.py'):
        parts = path.relative_to(root).parts
        if any(part.startswith('.') or part in EXCLUDED_DIRECTORY_NAMES for part in parts):
            continue
        files.append(path)
    return sorted(files)


def _line_matches(expected: str | re.Pattern[str], actual: str) -> bool:
    """
    Compare one header line against an expected exact line or pattern.

    Args:
        expected: Exact header line, or a compiled pattern for the copyright line.
        actual: Line read from the file.

    Returns:
        True if the line matches the expected entry.
    """
    if isinstance(expected, str):
        return actual == expected
    return expected.fullmatch(actual) is not None


def _has_license_header(path: pathlib.Path) -> bool:
    """
    Check that a file starts with the license header.

    Args:
        path: Python file to check.

    Returns:
        True if the first lines of the file are the header lines.
    """
    lines = path.read_text(encoding='utf-8').splitlines()
    actual = lines[:len(HEADER_LINES)]
    if len(actual) != len(HEADER_LINES):
        return False
    return all(_line_matches(expected, line) for expected, line in zip(HEADER_LINES, actual))


def test_python_files_are_discovered():
    """
    Ensure the search finds the application entry point, so the check cannot pass vacuously.
    """
    files = _python_files(REPOSITORY_ROOT)
    assert REPOSITORY_ROOT / 'source' / 'imperialism_remake' / 'start.py' in files


def test_every_python_file_has_license_header():
    """
    Ensure every Python file in the repository starts with the GPLv3-or-later license header.
    """
    missing = [
        str(path.relative_to(REPOSITORY_ROOT)).replace('\\', '/')
        for path in _python_files(REPOSITORY_ROOT)
        if not _has_license_header(path)
    ]
    assert not missing, 'Python files without the license header:\n' + '\n'.join(missing)
