"""Run with the camera connected. Windows input is replaced by a recording stub."""
import main as m
import sys
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QKeyEvent
from PySide6.QtCore import Qt,QEvent
m.app=app=QApplication([])
app.setStyleSheet(m.style)
events=[]
m.execute=events.append
w=m.Window()
w.save=lambda:None
w.setAttribute(Qt.WA_DontShowOnScreen)
w.show()
def check():
    print('hotkey:',w.hot,'camera:',w.ready,'frames/s:',w.stats[0].text(),flush=True)
    w.keyPressEvent(QKeyEvent(QEvent.KeyPress,Qt.Key_F11,Qt.NoModifier))
    w.keyPressEvent(QKeyEvent(QEvent.KeyPress,Qt.Key_Escape,Qt.NoModifier))
    if w.hot and w.ready:
        w.toggle()
        print('armed:',w.armed,flush=True)
        m.user.PostMessageW(m.wt.HWND(int(w.winId())),0x312,52,0)
    QTimer.singleShot(300,finish)
def finish():
    print('stopped:',not w.armed,'commands:',events,flush=True)
    w.quit()
QTimer.singleShot(11000,check)
sys.exit(app.exec())

