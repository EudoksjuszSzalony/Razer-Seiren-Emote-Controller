"""Offscreen Qt Quick pixel sampling of SEC2's real image provider."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from PIL import Image
from PySide6.QtCore import QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from sec2.thumbnail_provider import EmoteThumbnailProvider

with TemporaryDirectory() as folder:
    first = Image.new("RGB", (8, 8), (0, 0, 0))
    second = Image.new("RGB", (8, 8))
    for y in range(8):
        for x in range(8):
            second.putpixel((x, y), (255, 0, 0) if x < 4 else (0, 255, 0))
    first.save(Path(folder) / "Pixel.gif", save_all=True,
               append_images=[second], duration=[100, 100], loop=0)
    app = QGuiApplication(sys.argv)
    engine = QQmlApplicationEngine()
    engine.addImageProvider("secemotes", EmoteThumbnailProvider(Path(folder)))
    engine.warnings.connect(lambda warnings: [
        print("QML WARNING", warning.toString()) for warning in warnings])
    engine.loadData(b'''
import QtQuick
Window {
    objectName: "testWindow"
    width: 128
    height: 128
    visible: true
    color: "#000000"
    Image {
        objectName: "testImage"
        anchors.fill: parent
        source: "image://secemotes/Pixel.gif?v=1"
        asynchronous: true
        cache: true
        smooth: false
        mipmap: false
        fillMode: Image.PreserveAspectFit
    }
}
''')
    window = engine.rootObjects()[0]
    def verify():
        snapshot = window.grabWindow()
        if snapshot.isNull():
            print("OFFSCREEN_GRAB_UNAVAILABLE")
            app.exit(6)
            return
        colors = []
        for x in (15, 63, 64, 80):
            pixel = snapshot.pixelColor(x, 64)
            colors.append((pixel.red(), pixel.green(), pixel.blue()))
        print("SCREEN_SAMPLES", colors)
        if colors != [(255, 0, 0), (255, 0, 0), (0, 255, 0), (0, 255, 0)]:
            app.exit(5)
        else:
            print("SEC2 PIXEL_RENDER PASS")
            app.quit()
    QTimer.singleShot(800, verify)
    raise SystemExit(app.exec())
