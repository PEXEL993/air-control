"""Camera-free integration test using two MediaPipe sample photos."""
import sys
sys.argv.append('--test')
import main as m
from pathlib import Path
from engine import Engine,defaults
from vision import cv2,model,detect

root=Path(sys.argv[1]) if len(sys.argv)>2 else Path.cwd()
def sample(name):
    with model() as n:
        hs=detect(n,cv2.imread(str(root/(name+'.jpg'))),512)
    side,score,p,x,y=hs[0]
    # Align wrists so the switch between photos simulates a stationary hand.
    points=[(a-p[0][0]+.5,b-p[0][1]+.55,z) for a,b,z in p]
    return (side,score,points,points[8][0],points[8][1]/.75)
finger=sample('pointing_up')
closed=sample('fist')
for mode in (4,5):
    e=Engine()
    cfg=defaults()
    cfg['clickMode']=mode
    events=[]
    for i,h in enumerate(([finger]*18+[closed]*36)*2):
        k,ev,_=e.feed([h],i/24,cfg)
        if ev:events.append(ev[0])
    print(mode,events)
    assert events==(['move','click'] if mode==4 else ['move'])*2
m.app=m.QApplication([])
w=m.Window()
w.cameraSwitch.click()
assert w.net is None and not w.power.isEnabled() and w.cfg['cameraOff']
w.source.setCurrentIndex(1)
assert w.clickMode==2 and w.net is None
w.source.setCurrentIndex(2)
assert w.clickMode==4 and w.net is None
w.clickBox.setCurrentIndex(5)
assert w.cfg['clickMode']==5
print('Camera off and switch tests passed')
