import time
from face import mesh,detect_face
from contextlib import ExitStack
import cv2
import numpy as np
import mediapipe as mp
from PySide6.QtCore import QThread,Signal
cv2.setNumThreads(2)
clock=time.perf_counter

def model():
    return mp.solutions.hands.Hands(max_num_hands=2,model_complexity=0,
        min_detection_confidence=.58,min_tracking_confidence=.55)

def detect(net,bgr,width):
    h,w=bgr.shape[:2]
    frame=cv2.resize(bgr,(width,round(width*h/w))) if w>width else bgr
    rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
    rgb.flags.writeable=False
    r=net.process(rgb)
    hands=[]
    for lm,kind in zip(r.multi_hand_landmarks or [],r.multi_handedness or []):
        cls=kind.classification[0]
        p=[(v.x,v.y*h/w,v.z) for v in lm.landmark]
        hands.append((cls.label,cls.score,p,p[8][0],p[8][1]*w/h))
    return hands

def camera(index):
    for mode in [cv2.CAP_DSHOW,cv2.CAP_MSMF]:
        cap=cv2.VideoCapture(index,mode)
        if cap.isOpened():
            cap.set(3,640)
            cap.set(4,480)
            cap.set(5,30)
            return cap
        cap.release()
    raise RuntimeError('Камера недоступна. Проверьте доступ и номер камеры.')

class Capture(QThread):
    error=Signal(str)
    frame=None
    def run(self):
        cap=None
        try:
            cap=camera(self.index)
            while not self.isInterruptionRequested():
                ok,f=cap.read()
                if not ok: raise RuntimeError('Видеопоток прерван')
                self.frame=clock(),cv2.flip(f,1)
        except Exception as e: self.error.emit(str(e))
        finally:
            if cap is not None: cap.release()

def propagate(prev,gray,hands):
    h,w=gray.shape
    result=[]
    for side,score,p,_,_ in hands:
        old=np.float32([v[:2] for v in p])*w
        pts,ok,err=cv2.calcOpticalFlowPyrLK(prev,gray,old,None,winSize=(15,15),maxLevel=2)
        if not ok.all() or err.max()>28 or np.max(np.abs(pts-old))>w*.12:
            return []
        q=[(float(x)/w,float(y)/w,z) for (x,y),(_,_,z) in zip(pts,p)]
        result.append((side,score,q,q[8][0],q[8][1]*w/h))
    return result

class Vision(QThread):
    error=Signal(str)
    result=None
    mode=0
    def run(self):
        try:
            with ExitStack() as stack:
                net=stack.enter_context(model()) if self.mode!=1 else None
                face_net=stack.enter_context(mesh()) if self.mode else None
                face=None
                widths=[320,416,512,640]
                level=2
                n=0
                total=0
                prev=0
                flow=False
                tracked=[]
                gray=None
                while not self.isInterruptionRequested():
                    pair=self.cam.frame
                    if pair is None or pair[0]==prev:
                        self.msleep(2)
                        continue
                    prev,f=pair
                    t=clock()
                    if face_net and (self.mode==1 or n%3==0):
                        face=detect_face(face_net,f)
                    if self.mode==1:
                        self.result=prev,f,[],384,False,face
                        continue
                    new=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
                    if flow and tracked and t-prev<.085:
                        approx=propagate(gray,new,tracked)
                        tracked=[]
                        if approx:
                            self.result=prev,f,approx,widths[level],True,face
                            continue
                    hands=detect(net,f,widths[level])
                    gray,tracked=new,hands
                    total+=clock()-t
                    n+=1
                    self.result=prev,f,hands,widths[level],False,face
                    if n>=30:
                        flow=total>.86
                        if total>.91: level=max(0,level-1)
                        if total<.56: level=min(3,level+1)
                        total=n=0
        except Exception as e: self.error.emit(str(e))

