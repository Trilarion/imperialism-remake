# PySide6 bugs

Bug reports for the PySide6 team about crashes we found while developing this project, each with a
minimal example, the expected and the actual behavior, and the workaround used here.

- [Deleting a child whose signal is connected to a lambda holding its parent](#deleting-a-child-whose-signal-is-connected-to-a-lambda-holding-its-parent)
- [Deleting a child whose Python attribute holds its parent](#deleting-a-child-whose-python-attribute-holds-its-parent)
- [An exception raised by C code in a Python override of a virtual method](#an-exception-raised-by-c-code-in-a-python-override-of-a-virtual-method)

## Environment

All bugs were found with:

- PySide6 6.12.1 and shiboken6 6.12.1 (Qt 6.12.1), installed from the wheels with pip
- Python 3.11.9, 64 bit (MSC v.1938)
- Windows 11 Home, 64 bit, build 10.0.26300

Other versions and operating systems have not been tested.

## Deleting a child whose signal is connected to a lambda holding its parent

Deleting a `QObject` crashes the Python process if one of its signals is connected to a lambda (or
`functools.partial`) that holds the last reference to the parent of the object.

### Shortest example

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

### Example with deleteLater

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

### Expected behavior

The child is deleted, the connection is removed, the parent may be deleted as well, and the script
prints `OK`.

### Actual behavior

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

### Analysis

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

### Variants that do not crash

Each of these changes to the `deleteLater` example avoids the crash:

- Another reference to the parent is kept, for example in a global list.
- The signal is connected to a bound method of the parent (`parent.slot`) instead of a lambda.
- The lambda does not refer to the parent.
- The child is not deleted.

Connecting to `functools.partial(Parent.slot, parent)` crashes like the lambda.

### Workaround

Connect signals of child objects to bound methods of the parent instead of lambdas or partials that
hold the parent. The game lobby
([game_lobby_widget.py](../../source/imperialism_remake/client/lobby/game_lobby_widget.py)) does
this, and `test_destroying_lobby_with_replaced_page` in
[test_client_game_lobby.py](../../tests/test/test_client_game_lobby.py) guards it.

## Deleting a child whose Python attribute holds its parent

Deleting a `QObject` crashes the Python process if an attribute of its Python wrapper holds the last
reference to the parent of the object, and nothing else refers to the wrapper of the object. This is
probably the same bug as the previous one, reached through an attribute instead of a connection.

### Example

```python
from PySide6.QtCore import QCoreApplication, QObject, QTimer

app = QCoreApplication([])


def scenario():
    parent = QObject()
    child = QObject(parent)
    child.keep = parent
    child.deleteLater()


scenario()
QTimer.singleShot(0, app.quit)
app.exec()
print("OK")
```

### Example with a dialog that closes

How we found it: a window with a parent and `WA_DeleteOnClose` drops the last other reference to
itself when it closes, and one of its attributes holds the parent.

```python
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QApplication, QWidget

app = QApplication([])


class Dialog(QWidget):
    def closeEvent(self, event):
        holder.clear()


holder = {}


def scenario():
    parent = QWidget()
    dialog = Dialog(parent, Qt.WindowType.Window)
    dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    dialog.keep = parent
    holder['dialog'] = dialog
    dialog.show()
    dialog.close()


scenario()
QTimer.singleShot(0, app.quit)
app.exec()
print("OK")
```

### Expected behavior

The child is deleted, its wrapper releases the attribute, the parent may be deleted as well, and the
script prints `OK`.

### Actual behavior

Both examples crash every time and `OK` is not printed. The first example aborts with exit code
`0xC0000409`; with `python -X faulthandler` it prints:

```text
Fatal Python error: Aborted

Current thread 0x000024a8 (most recent call first):
  File "example.py", line 15 in <module>

Extension modules: shiboken6.Shiboken, PySide6.QtCore (total: 2)
```

The dialog example ends with exit code `0xC0000005`, offscreen and on the Windows platform alike;
with `python -X faulthandler` it prints:

```text
Windows fatal exception: access violation

Current thread 0x00001d68 (most recent call first):
  File "example.py", line 27 in <module>
```

### Analysis

Observed with `weakref.finalize` on both wrappers and slots on both `destroyed` signals that do not
refer to the objects, the first example prints, in this order:

1. The wrapper of the child is finalized, while the child is being deleted.
2. The wrapper of the parent is finalized, because the attribute of the child held the last reference
   to it.
3. The parent emits `destroyed`.
4. The child emits `destroyed`, after its parent.

Then the process crashes. As in the previous bug, our interpretation is that the parent is destroyed
while the destructor of the child is still running, and deletes the child a second time.

### Variants that do not crash

Each of these changes to the first example avoids the crash:

- The attribute does not refer to the parent, for example `child.keep = QObject()`.
- Another reference to the parent is kept, for example in a global list.
- Another reference to the child is kept, so its wrapper is not finalized while the child is deleted.
- The parent holds the child in an attribute, instead of the child holding the parent.
- The child is deleted with `shiboken6.delete(child)` while the caller still holds `child`.

Holding the parent indirectly, for example `child.keep = [parent]` or in a closure stored in an
attribute, crashes in the same way. Calling `gc.collect()` before the deletion does not help.

### Workaround

Keep another reference to the parent window, or to the child, for as long as the child can be
deleted. The client holds its main window. It also keeps its reference to the server monitor dialog
([application.py](../../source/imperialism_remake/client/app/application.py)) after the dialog closes,
instead of clearing it in the close callback. Without that, the close callback, a closure that held
the client, crashed `test_second_show_reuses_open_monitor` in
[test_client_server_monitor.py](../../tests/test/test_client_server_monitor.py), where only that
closure held the stand-in for the client and pytest-qt holds widgets added with `qtbot.addWidget`
only weakly.

An object owned by a graphics scene must not hold the scene either. The workers on the map
([workforce_animated_widget.py](../../source/imperialism_remake/client/map/workforce_animated_widget.py))
store only their graphics item and ask it for its scene. When they also stored the scene, the garbage
collector could crash after a map was given up, depending on the order in which it cleared the
objects. `test_workers_can_be_collected_with_their_scene` in
[test_client_game_selected_object.py](../../tests/test/test_client_game_selected_object.py) guards
this.

## An exception raised by C code in a Python override of a virtual method

If a Python override of a virtual method is called from C++ and code written in C raises an exception
inside it, the Python process crashes instead of reporting the exception. Code written in C is, for
example, a built-in function such as `int` or a PySide6 method that is called with wrong argument
types.

### Example

```python
from PySide6.QtCore import QCoreApplication, QEvent, QObject


class Receiver(QObject):
    def event(self, event):
        int("x")
        return super().event(event)


app = QCoreApplication([])
QCoreApplication.sendEvent(Receiver(), QEvent(QEvent.Type.User))
print("OK")
```

### Expected behavior

The `ValueError` from `int("x")` is reported as for an exception raised with `raise` in the same
place. Replacing `int("x")` with `raise ValueError("x")` gives:

```text
Traceback (most recent call last):
  File "example.py", line 11, in <module>
    QCoreApplication.sendEvent(Receiver(), QEvent(QEvent.Type.User))
  File "example.py", line 6, in event
    raise ValueError("x")
ValueError: Error calling Python override of QObject::event(): x
```

The script then ends with exit code 1.

### Actual behavior

The process crashes every time with exit code `0xC0000005`, no exception is reported and `OK` is not
printed. With `python -X faulthandler` the example prints:

```text
Windows fatal exception: access violation

Current thread 0x000039b0 (most recent call first):
  File "example.py", line 11 in <module>
```

### Variants

These exceptions in the override crash in the same way:

- `1 / 0` (`ZeroDivisionError`) and `len(1)` (`TypeError`).
- A PySide6 method called with wrong argument types, for example `QPoint().setX("x")` or
  `QRect().contains("x")`, both raising `TypeError`.

These are reported as expected and do not crash:

- `raise ValueError("x")` or `raise TypeError("x")`, also inside a Python function that the override
  calls.
- An `AttributeError` from accessing a missing attribute, for example `None.foo`.
- An exception that is caught inside the override with `try` and `except`.
- `QPoint().setX("x")` in a slot that a `QTimer` calls, instead of in an override: the `TypeError`
  is printed and the application continues.

The same happens with widgets, for example in `QWidget.mousePressEvent` during a mouse click.
Outside of an override, a PySide6 method called with wrong argument types raises `TypeError` as
documented.

### Analysis

Our interpretation, not confirmed with a debugger: the exceptions that crash are the ones that code
written in C sets without creating the exception object, for example with `PyErr_SetString`. Until
the exception is normalized, its value is a string and not an exception instance. A `raise`
statement creates the instance right away, and Python creates the instance of an `AttributeError`
in order to set its `name` and `obj` attributes. The code that adds "Error calling Python override
of ..." to the message might treat the value as an exception instance without normalizing it first.

PySide6 also prints a line starting with `FIXME qt_isinstance(` while it builds the message for wrong
argument types. That line also appears outside of overrides, where nothing crashes, so it seems to
be unrelated.

### Workaround

Avoid wrong argument types in overrides of virtual methods, such as event handlers, and test the
overrides, because a mistake there crashes the application without a traceback. Run tests with
`python -X faulthandler` to see at least the line of the crash. The mini map
([mini_map.py](../../source/imperialism_remake/client/map/mini_map.py)) converts the click
position with `toPoint()` in `mousePressEvent`, because `QGraphicsView.mapToScene` accepts no
`QPointF`. Without that conversion, a click crashed the tests in this way.
