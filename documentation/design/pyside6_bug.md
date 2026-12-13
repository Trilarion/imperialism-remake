# PySide6 crash: deleting a child whose signal is connected to a lambda holding its parent

Deleting a `QObject` crashes the Python process if one of its signals is connected to a lambda (or
`functools.partial`) that holds the last reference to the parent of the object.

## Environment

- PySide6 6.12.1 and shiboken6 6.12.1 (Qt 6.12.1), installed from the wheels with pip
- Python 3.11.9, 64 bit (MSC v.1938)
- Windows 11 Home, 64 bit, build 10.0.26300

Other versions and operating systems have not been tested.

## Shortest example

```python
from PySide6.QtCore import QObject
import shiboken6


def scenario():
    parent = QObject()
    child = QObject(parent)
    child.objectNameChanged.connect(lambda: parent)
    return child


child = scenario()
shiboken6.delete(child)
print("OK")
```

## Example with deleteLater

The same crash without calling shiboken6 directly, as it happens in an application:

```python
from PySide6.QtCore import QCoreApplication, QObject, QTimer

app = QCoreApplication([])


def scenario():
    parent = QObject()
    child = QObject(parent)
    child.objectNameChanged.connect(lambda: parent)
    child.deleteLater()


scenario()
QTimer.singleShot(0, app.quit)
app.exec()
print("OK")
```

## Expected behavior

The child is deleted, the connection is removed, the parent may be deleted as well, and the script
prints `OK`.

## Actual behavior

The process is aborted every time and `OK` is not printed. The exit code of the `deleteLater`
example is `0xC0000409`. With `python -X faulthandler` the shortest example prints:

```text
Fatal Python error: Aborted

Current thread 0x00002010 (most recent call first):
  File "example.py", line 13 in <module>

Extension modules: shiboken6.Shiboken, PySide6.QtCore (total: 2)
```

With widgets, for example a `QPushButton` in a `QWidget` with `clicked` connected to the lambda, the
`deleteLater` example ends with `Windows fatal exception: access violation` instead.

## Analysis

Observed with a weak reference and a finalizer on the parent:

1. After `scenario()` returns, the parent is still alive, also after `gc.collect()`. Only the
   connected lambda refers to it.
2. When the child is deleted, its `destroyed` signal is emitted first.
3. The Python wrapper of the parent is finalized next, while the child is still being deleted.
4. The process crashes.

Our interpretation, not confirmed with a native debugger: the destructor of the child removes the
connection and releases the lambda. This drops the last reference to the parent, so the parent is
destroyed and deletes its children, including the child whose destructor is still running. The child
is deleted twice. Releasing the callable only after the destructor of the sender has finished might
avoid this.

## Variants that do not crash

Each of these changes to the `deleteLater` example avoids the crash:

- Another reference to the parent is kept, for example in a global list.
- The signal is connected to a bound method of the parent (`parent.slot`) instead of a lambda.
- The lambda does not refer to the parent.
- The child is not deleted.

Connecting to `functools.partial(Parent.slot, parent)` crashes like the lambda.

## Workaround

Connect signals of child objects to bound methods of the parent instead of lambdas or partials that
hold the parent. The game lobby
([game_lobby_widget.py](../../source/imperialism_remake/client/lobby/game_lobby_widget.py)) does
this, and `test_destroying_lobby_with_replaced_page` in
[test_client_game_lobby.py](../../tests/test/test_client_game_lobby.py) guards it.
