"""Translate a public MediaPipe palm image and run actual inference."""
import sys
import numpy as np
from vision import cv2,model,detect,propagate
from engine import Engine,defaults,classify
f=cv2.imread(sys.argv[1])
h,w=f.shape[:2]
print('image',w,h)
for sign in [1,-1]:
    e=Engine()
    actions=[]
    flow=0
    prev=None
    with model() as n:
        for i in range(22):
            off=sign*max(0,min(i-4,10))*.023
            frame=cv2.warpAffine(f,np.float32([[.72,0,(.14+off)*w],[0,.72,.14*h]]),(w,h))
            hs=detect(n,frame,512)
            gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
            if prev is not None and old:
                tracked=propagate(prev,gray,old)
                flow+=bool(tracked)
            prev,old=gray,hs
            k,a,_=e.feed(hs,1+i*.047,defaults())
            if a:actions.append(a[0])
    print(sign,actions,'flow frames',flow)

