from math import dist
import cv2
import mediapipe as mp

def mesh():
    return mp.solutions.face_mesh.FaceMesh(max_num_faces=1,min_detection_confidence=.6,min_tracking_confidence=.6)

def detect_face(net,f):
    h,w=f.shape[:2]
    frame=cv2.resize(f,(384,round(384*h/w)))
    result=net.process(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
    if not result.multi_face_landmarks:return None
    return [(v.x,v.y*h/w) for v in result.multi_face_landmarks[0].landmark]

def angles(p):
    # Nose relative to cheek and forehead/chin axes in image coordinates.
    def ratio(a,b):
        x,y=p[a]
        u,v=p[b]
        return ((p[1][0]-x)*(u-x)+(p[1][1]-y)*(v-y))/max(.0001,dist(p[a],p[b])**2)
    return ratio(234,454),ratio(10,152)

class Pointer:
    def __init__(self):
        self.center=None
        self.pos=None
        self.reset()
    def reset(self):
        self.anchor=None
        self.since=0
        self.lock=False
        self.progress=0
        self.opened=None
        self.mouth_lock=False
        self.last=-10
    def head(self,p,c):
        if not p or not self.center:return None
        a,b=angles(p)
        speed=c['speed']/135
        dest=[max(.01,min(.99,.5+(a-self.center[0])*3.6*speed)),
              max(.01,min(.99,.5+(b-self.center[1])*5.8*speed))]
        if self.pos:
            if dist(self.pos,dest)<.009:return self.pos
            smooth=max(.55,c['smooth']/100)
            dest=[s*smooth+d*(1-smooth) for s,d in zip(self.pos,dest)]
        self.pos=dest
        return dest
    def click(self,pos,face,t,mode):
        if t-self.last>.24:self.reset()
        self.last=t
        if mode==3:
            if not face:return False
            gap=dist(face[13],face[14])/max(.001,dist(face[61],face[291]))
            if gap<.19:
                self.opened=None
                self.mouth_lock=False
                self.progress=0
            elif gap>.42 and not self.mouth_lock:
                if self.opened is None:self.opened=t
                self.progress=min(1,(t-self.opened)/.36)
                if self.progress>=1:
                    self.mouth_lock=True
                    return True
            return False
        if mode not in (1,2):return False
        if self.anchor is None or dist(pos,self.anchor)>(.05 if self.lock else .023):
            self.anchor=pos[:]
            self.since=t
            self.lock=False
        self.progress=min(1,(t-self.since)/(.85 if mode==1 else 1.35))
        if self.progress>=1 and not self.lock:
            self.lock=True
            return True
        return False

