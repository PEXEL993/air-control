import sys,glob,statistics
from vision import *
from engine import classify
from PySide6.QtCore import QCoreApplication
app=QCoreApplication([])
if '--camera' not in sys.argv:
    for name in glob.glob('*.jpg'):
        with model() as net:
            f=cv2.imread(name)
            hs=detect(net,f,512)
            print(name,[(a,round(s,2),classify(p)) for a,s,p,x,y in hs])
            start=clock()
            for i in range(60): hs=detect(net,f,416)
            print(len(hs),'hands, inference ms',round((clock()-start)*1000/60,1))
else:
    cam=Capture()
    cam.index=0
    v=Vision()
    v.cam=cam
    cam.error.connect(print)
    v.error.connect(print)
    cam.start()
    v.start()
    samples=[]
    last=0
    end=clock()+12
    while clock()<end:
        app.processEvents()
        r=v.result
        if r and r[0]!=last:
            last=r[0]
            samples.append((last,1000*(clock()-last),r[3],len(r[2])))
        time.sleep(.002)
    v.requestInterruption()
    cam.requestInterruption()
    v.wait()
    cam.wait()
    if len(samples)>10:
        rows=samples[5:]
        print('FPS',round((len(rows)-1)/(last-rows[0][0]),2),'median ms',statistics.median(i[1] for i in rows),'p95',sorted(i[1] for i in rows)[int(.95*len(rows))],'width',rows[-1][2],'max hands',max(i[3] for i in rows))
    else: print('no feed')

