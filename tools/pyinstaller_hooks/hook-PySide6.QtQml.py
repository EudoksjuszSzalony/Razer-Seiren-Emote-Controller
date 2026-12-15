"""Studio only: collect runtime QML imports, not the entire installed Qt SDK."""
from pathlib import PurePosixPath

from PyInstaller.utils.hooks.qt import add_qt6_dependencies, pyside6_library_info


def required_qml(entry):
    # collect_qtqml_files returns (source, destination directory).
    parts = PurePosixPath(entry[1].replace("\\", "/")).parts
    try:
        relative = parts[parts.index("qml") + 1:]
    except ValueError:
        raise RuntimeError(f"Unexpected Qt QML destination: {entry[1]}")
    if not relative:
        return True
    if relative[0] in {"QtQml", "QtCore", "QtNetwork"}:
        return True
    if relative[0] != "QtQuick":
        return False
    if len(relative) == 1:
        return True
    if relative[1] in {"Layouts", "Templates", "Window", "NativeStyle", "Effects"}:
        return True
    if relative[1] == "Controls":
        return len(relative) == 2 or relative[2] in {"Basic", "impl", "Native"}
    return False


hiddenimports, binaries, datas = add_qt6_dependencies(__file__)
qml_binaries, qml_datas = pyside6_library_info.collect_qtqml_files()
binaries += [entry for entry in qml_binaries if required_qml(entry)]
datas += [entry for entry in qml_datas if required_qml(entry)]
