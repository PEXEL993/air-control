import random,math,time
from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QPainter,QPainterPath,QColor,QPen,QFont,QImage,QLinearGradient,QBrush
from PySide6.QtCore import Qt,QPointF,QRectF
from engine import label
from vision import mp
ICE='#83e2ff'

class Feed(QWidget):
    demo=False
    face=None
    progress=0
    portrait=False
    recording=False
    mode=0
    pointer=None
    data=None
    toast=''
    until=0
    message='Запуск камеры…'
    def __init__(self):
        super().__init__()
        self.setMinimumSize(420,320)
        self.paths={}
        self.sparks=[]
    def notify(self,msg):
        self.toast=msg
        self.until=time.perf_counter()+1.6
    def push(self,frame,hands,k,approx):
        h,w=frame.shape[:2]
        self.data=QImage(frame.data,w,h,frame.strides[0],QImage.Format_BGR888).copy(),hands,k,approx
        if self.demo:
            alive=set()
            for j,(side,s,p,*_) in enumerate(hands):
                for i in [4,8,12,16,20]:
                    key=(side,j,i)
                    alive.add(key)
                    path=self.paths.setdefault(key,[])
                    x,y,_=p[i]
                    path.append((x,y))
                    del path[:-18]
                    if len(path)>1 and math.dist(path[-2],path[-1])>.006:
                        self.sparks.append((x,y,random.uniform(-.007,.007),random.uniform(-.007,.007),16))
            self.paths={k:v for k,v in self.paths.items() if k in alive}
            self.sparks=[(x+u,y+v,u,v+.00025,n-1) for x,y,u,v,n in self.sparks if n>1]
        else:
            self.paths.clear()
            self.sparks.clear()
        self.update()
    def paintEvent(self,e):
        g=QPainter(self)
        g.setRenderHint(QPainter.Antialiasing)
        r=QRectF(self.rect())
        clip=QPainterPath()
        clip.addRoundedRect(r,18,18)
        g.setClipPath(clip)
        g.fillRect(r,QColor('#090e14'))
        def txt(x,y,text,size=10,color=ICE):
            g.setPen(QColor(color))
            g.setFont(QFont('Consolas',size,QFont.Bold))
            g.drawText(QPointF(x,y),text)
        if self.data is None:
            g.setPen(QColor(ICE))
            g.drawText(r,Qt.AlignCenter|Qt.TextWordWrap,self.message)
            g.end()
            return
        im,hands,k,approx=self.data
        w=min(r.width(),r.height()*im.width()/im.height())
        h=w*im.height()/im.width()
        l,t=(r.width()-w)/2,(r.height()-h)/2
        g.drawImage(QRectF(l,t,w,h),im)
        fade=QLinearGradient(0,0,0,r.height())
        for stop,c in [(0,'#a009111a'),(.27,'#1009111a'),(.67,'#1009111a'),(1,'#da080d14')]:
            fade.setColorAt(stop,QColor(c))
        g.fillRect(r,QBrush(fade))
        def point(a): return QPointF(l+w*a[0],t+w*a[1])
        now=time.perf_counter()
        if self.face:
            pts=[point(v) for v in self.face]
            g.setPen(QPen(QColor(119,224,255,170),1.25))
            for a,b in mp.solutions.face_mesh.FACEMESH_CONTOURS:g.drawLine(pts[a],pts[b])
            if self.demo:
                g.setPen(QPen(QColor(123,218,255,46),.75))
                for a,b in mp.solutions.face_mesh.FACEMESH_TESSELATION:g.drawLine(pts[a],pts[b])
            g.setPen(QPen(QColor(ICE),3))
            g.drawPoint(pts[1])
        if self.demo:
            g.setPen(QPen(QColor(135,226,255,18),1))
            for y in range(0,self.height(),6): g.drawLine(0,y,self.width(),y)
            for path in self.paths.values():
                for j in range(1,len(path)):
                    f=j/len(path)
                    for width,a in [(11,42),(3,225)]:
                        g.setPen(QPen(QColor(70,219,255,int(a*f)),width*f,Qt.SolidLine,Qt.RoundCap))
                        g.drawLine(point(path[j-1]),point(path[j]))
            for x,y,u,v,n in self.sparks:
                g.setPen(QPen(QColor(178,245,255,n*15),n*.22))
                g.drawPoint(point((x,y)))
        for side,score,p,*_ in hands:
            pts=list(map(point,p))
            for width,c in [(6,'#5011b6ff'),(1.7,ICE if side=='Right' else '#fafcff')]:
                g.setPen(QPen(QColor(c),width))
                for i,j in mp.solutions.hands.HAND_CONNECTIONS: g.drawLine(pts[i],pts[j])
            g.setPen(QPen(QColor('#0d567a'),1))
            g.setBrush(QColor('#ecffff'))
            for i,v in enumerate(pts):
                d=4 if i in (4,8,12,16,20) else 2.7
                g.drawEllipse(v,d,d)
            g.setBrush(Qt.NoBrush)
            g.setPen(QPen(QColor(ICE),1.6))
            g.drawEllipse(pts[8],11,11)
            if self.demo:
                v=pts[9]
                for i in range(3):
                    d=38+i*12
                    g.drawArc(QRectF(v.x()-d,v.y()-d,2*d,2*d),int(now*130*(-1)**i%360)*16,16*(210-i*44))
                txt(v.x()+56,v.y()-35,side.upper()+' / 21')
        if self.portrait:
            margin=(r.width()-h*9/16)/2
            for x in [0,r.width()-margin]:
                g.fillRect(QRectF(x,0,margin,r.height()),QColor(4,9,15,155))
            g.setPen(QPen(QColor(155,226,255,160),1,Qt.DashLine))
            g.drawRect(QRectF(margin-2,t-2,h*9/16+4,h+4))
            if self.recording:txt(20,65,'● REC   F9',12,'#ff746d')
            txt(margin+10,t+28,'9:16   /   AIR')
        if self.pointer:
            x,y=self.pointer
            x,y=l+x*w,t+y*h
            g.setPen(QPen(QColor('#ffffff'),2))
            g.drawEllipse(QPointF(x,y),6,6)
            g.setPen(QPen(QColor(ICE),4))
            g.drawArc(QRectF(x-17,y-17,34,34),90*16,-int(5760*self.progress))
        txt(23,33,'◉  AIR VISION    /    '+('STUDIO' if self.demo else 'LOCAL'))
        txt(r.width()-115,33,'FACE 468' if self.mode==1 else 'FLOW' if approx else 'MP  /  21')
        txt(23,r.height()-25,('ЛИЦО' if self.face else 'НЕТ ЛИЦА') if self.mode==1 else label(k).upper(),16,'#ffffff')
        if self.until>now:
            g.setOpacity(min(1,(self.until-now)*4,(1.6-self.until+now)*9))
            g.setFont(QFont('Segoe UI',11,QFont.Bold))
            box=QRectF(0,0,g.fontMetrics().horizontalAdvance(self.toast)+46,44)
            box.moveCenter(QPointF(r.width()/2,80+10*g.opacity()))
            g.setPen(Qt.NoPen)
            g.setBrush(QColor(ICE))
            g.drawRoundedRect(box,22,22)
            g.setPen(QColor('#10212d'))
            g.drawText(box,Qt.AlignCenter,self.toast)
        g.end()

