from PySide6.QtCore import QThread,Signal
from PySide6.QtGui import QImage
from queue import Queue,Empty,Full
from pathlib import Path
import cv2,numpy as np

class Movie(QThread):
    error=Signal(str)
    def __init__(self,path):
        super().__init__()
        self.path=path
        self.frames=Queue(4)
        self.last=-1
        self.end=False
        self.failed=False
    def capture(self,feed,now):
        if self.end or not feed.data:return
        if self.last<0:self.startAt=now
        n=round((now-self.startAt)*15)
        if n<=self.last:return
        pic=feed.data[0]
        h=min(feed.height(),round(feed.width()*pic.height()/pic.width()))
        w=round(h*9/16)
        im=feed.grab().toImage()
        d=im.devicePixelRatio()
        w,h=round(w*d),round(h*d)
        im=im.copy((im.width()-w)//2,(im.height()-h)//2,w,h).convertToFormat(QImage.Format_RGB888)
        try:
            self.frames.put_nowait((n,im))
            self.last=n
        except Full:pass
    def run(self):
        out=cv2.VideoWriter(self.path,cv2.VideoWriter_fourcc(*'mp4v'),15,(540,960))
        try:
            if not out.isOpened():raise RuntimeError('Не удалось создать видео')
            i=0
            while not self.end or not self.frames.empty():
                try:n,im=self.frames.get(timeout=.1)
                except Empty:continue
                a=np.frombuffer(im.constBits(),np.uint8).reshape(im.height(),im.bytesPerLine())
                bgr=cv2.cvtColor(a[:,:im.width()*3].reshape(im.height(),-1,3),cv2.COLOR_RGB2BGR)
                frame=cv2.resize(bgr,(540,960))
                while i<=n:
                    out.write(frame)
                    i+=1
        except Exception as e:
            self.failed=True
            self.error.emit(str(e))
        finally:out.release()

