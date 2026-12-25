"""Run with AIR CONTROL closed. No screenshots or camera files, no system input."""
import main as m
import sys
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtCore import QEventLoop,QTimer
def wait(ms):
    loop=QEventLoop()
    QTimer.singleShot(ms,loop.quit)
    loop.exec()
m.app=app=m.QApplication([])
app.setQuitOnLastWindowClosed(False)
app.setWindowIcon(QIcon('air.ico'))
m.execute=lambda event:None
w=m.Window()
w.save=lambda:None
w.setAttribute(Qt.WA_DontShowOnScreen)
w.show()
w.tray.showMessage=lambda *args:None
try:
    for _ in range(150):
        wait(100)
        if w.ready:break
    assert w.hot and w.ready,(w.hot,w.ready)
    w.toggle()
    assert w.armed
    w.showMinimized()
    for phase in ('minimized','tray'):
        if phase=='tray':
            w.toTray()
            assert not w.isVisible()
        start=w.last
        wait(12000)
        print(phase,'camera advanced',round(w.last-start,2),'armed',w.armed,flush=True)
        assert w.last>start+10 and w.armed
    m.user.PostMessageW(m.wt.HWND(int(w.winId())),0x312,52,0)
    wait(400)
    assert not w.armed
    print('F8 message stopped controls while hidden')
    w.restore()
    w.closeOption.setChecked(False)
    w.close()
    assert w.cam is None and w.net is None and w.quitting
    print('Camera released on close')
finally:w.quit()



