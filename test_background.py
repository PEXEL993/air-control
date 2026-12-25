"""Test the Windows tray lifecycle and background gesture path without OS input."""
import os,sys,time
sys.argv.append('--test')
import main as m
from test_engine import hand
from types import SimpleNamespace
from PySide6.QtCore import Qt

m.app=app=m.QApplication([])
app.setQuitOnLastWindowClosed(False)
name='AirTest-'+str(os.getpid())
srv=m.single_instance(app,name)
assert srv
w=m.Window()
w.setAttribute(Qt.WA_DontShowOnScreen)
w.timer.stop()
w.show()
m.bind_restore(srv,w)
events=[]
m.execute=events.append
w.notice=lambda *args:None
w.tray.showMessage=lambda *args:None
w.tray.isVisible=lambda:True
w.net=SimpleNamespace(result=None)
w.hot=True
w.armed=True
w.enableAt=0
base=time.perf_counter()
now=base
m.clock=lambda:now

def frames(pose,count):
    global now
    for _ in range(count):
        now+=.04
        w.net.result=(now-.02,None,[hand(pose)],320,False,None)
        w.tick()
w.showMinimized()
app.processEvents()
assert w.isMinimized()
frames('1000',14)
frames('0000',15)
assert [e[0] for e in events]==['move','click'],events
print('Minimized: move + single click OK')
w.closeOption.setChecked(True)
w.close()
assert not w.isVisible() and w.armed
frames('1000',14)
frames('0000',15)
assert [e[0] for e in events]==['move','click']*2
print('Tray: move + single click OK')
now+=.2
w.net.result=(now-.19,None,[],320,False,None)
w.tick()
assert w.armed and len(events)==4
frames('1000',10)
now+=1
w.tick()
assert not w.armed and not w.ready
print('Stale frame skipped, prolonged loss stopped controls')
assert m.single_instance(app,name) is None
for i in range(25):
    app.processEvents()
    if w.isVisible():break
    time.sleep(.02)
assert w.isVisible() and not w.isMinimized()
print('Existing window restored')
w.hot=False
w.net=None
w.closeOption.setChecked(False)
w.close()
assert w.quitting and not w.isVisible()
print('Close exits OK')

