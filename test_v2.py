import sys
sys.argv.append('--test')
import main as m
import numpy as np
from face import Pointer
import tempfile
from pathlib import Path
from macros import Recorder
from video import Movie
from types import SimpleNamespace
m.app=m.QApplication([])
m.app.setStyleSheet(m.style)
w=m.Window()
p=Pointer()
assert sum(p.click([.3,.4],None,i/20,1) for i in range(50))==1
assert sum(p.click([.5,.4],None,3+i/20,2) for i in range(50))==1
face=[(.3,.3)]*468
face[291]=(.5,.3)
face[14]=(.3,.45)
p.reset()
assert sum(p.click([.3,.4],face,i/20,3) for i in range(50))==1
p.center=m.angles(face)
assert p.head(face,w.cfg)==[.5,.5]
r=Recorder(w)
r.name.setEditText('Demo')
r.toggle()
r.capture(('move',[.3,.6]),1)
r.capture(('click',''),2)
r.capture(('scroll',1),3)
r.toggle()
r.commit()
assert len(r.bank['Demo'])==3
w.cfg['macros']=r.bank
ed=m.Editor(w)
ed.pose.setCurrentIndex(ed.keys.index('1001'))
ed.action.setCurrentIndex(list(m.ACTIONS).index('macro'))
ed.add()
assert ed.rules['1001']==['macro','Demo']
events=[]
m.execute=events.append
w.armed=True
w.enableAt=0
w.dispatch(('macro','Demo'),m.clock())
f=np.zeros((480,640,3),np.uint8)
w.net=SimpleNamespace()
for i in range(3):
    w.due=0
    w.net.result=(m.clock(),f,[],320,False,None)
    w.tick()
assert [e[0] for e in events]==['move','click','scroll'] and not w.armed
w.net=None
w.dispatch(('macro','Demo'),m.clock())
w.stop()
assert not w.queue
w.vertical.click()
w.grab()
with tempfile.TemporaryDirectory() as tmp:
    path=str(Path(tmp)/'sample.mp4')
    movie=Movie(path)
    movie.start()
    for i in range(16):
        f[:,:,1]=i*12
        w.feed.push(f,[],'',False)
        movie.capture(w.feed,i/15)
        m.time.sleep(.03)
    movie.end=True
    movie.wait()
    cap=m.cv2.VideoCapture(path)
    ok,frame=cap.read()
    assert ok and frame.shape==(960,540,3)
    print('video frames',cap.get(7),'fps',cap.get(5))
    cap.release()
print('PASS: dwell, mouth, head, recording, binding, playback, stop, MP4')
