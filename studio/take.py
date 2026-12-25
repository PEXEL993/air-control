import sys,os,math,time,json,ctypes,ctypes.wintypes as wt
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent))
from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *
from main import execute
from vision import Capture,Vision,clock,cv2,np
from engine import Engine,defaults
from display import Feed
from face import Pointer,angles
from queue import Queue
from threading import Thread
from privacy import private_frame

plan=[(4,'Покажи мышку и убери её в сторону'),(4,'Подними раскрытую ладонь'),(5,'Веди указательным пальцем к центру'),(5,'Укажи на экран и сожми кулак'),(5,'Покажи V и опусти кисть вниз'),(5,'Смахни раскрытой ладонью вправо'),(5,'Убери руки и плавно поверни голову'),(4,'Посмотри в камеру и улыбнись')]
ends=np.cumsum([x[0] for x in plan])
cyan='#71ebff'
def ink(g,x,y,s,size,c='white',bold=True):
    font=QFont('Segoe UI')
    font.setPixelSize(int(size))
    font.setBold(bold)
    g.setFont(font)
    g.setPen(QColor(c))
    g.drawText(QPointF(x,y),s)
def fill(g,x,y,w,h,c):
    g.fillRect(QRectF(x,y,w,h),QColor(c))
def saveframes(q,folder):
    with (folder/'frames.jsonl').open('w') as out:
        while True:
            item=q.get()
            if item is None:break
            n,t,f,hs,face,stage,pic,cursor,flags=item
            cv2.imwrite(str(folder/f'{n:04d}.jpg'),f,[cv2.IMWRITE_JPEG_QUALITY,95])
            pic.save(str(folder/f'{n:04d}s.jpg'),'JPG',94)
            print(json.dumps([n,t,hs,face,stage,cursor,flags]),file=out,flush=True)

class Deck(QWidget):
    def __init__(self,index):
        super().__init__()
        self.index=index
        self.setWindowTitle(['AIR  /  Gallery','AIR  /  Orbit'][index])
        self.setWindowFlag(Qt.FramelessWindowHint)
        self.setMouseTracking(True)
        self.scroll=0
        self.opened=False
        self.cached=None
    def mousePressEvent(self,e):
        if e.button()==Qt.LeftButton and studio.running and studio.stage>=2:
            self.opened=True
            self.cached=None
            studio.clicked=True
            self.update()
    def wheelEvent(self,e):
        if studio.running:
            self.scroll=max(-2,min(6,self.scroll-e.angleDelta().y()/240))
            studio.wheeled=True
            self.cached=None
            self.update()
    def keyPressEvent(self,e):
        if e.key()==Qt.Key_Escape:studio.finish()
    def paintEvent(self,e):
        g=QPainter(self)
        g.setRenderHint(QPainter.Antialiasing)
        g.scale(self.width()/1600,self.height()/900)
        fill(g,0,0,1600,900,'#090e18')
        fill(g,0,0,1600,174,'#16202e')
        ink(g,48,53,'AIR CONTROL    /    '+('СТАРТ' if studio.stage<0 else 'ДУБЛЬ  01')+'     •     '+str(max(0,studio.stage+1))+' / 8',24,cyan)
        ink(g,48,121,studio.prompt,43)
        ink(g,1240,100,studio.counter,55,cyan)
        fill(g,0,170,1600*studio.progress,4,cyan)
        if studio.preview.data:
            g.drawImage(QRectF(1380,8,206,154),studio.preview.data[0])
        if self.cached is None:
            im=QImage(1600,726,QImage.Format_RGB32)
            b=QPainter(im)
            b.setRenderHint(QPainter.Antialiasing)
            fill(b,0,0,1600,726,'#091020')
            color=['#68e2ff','#b7ff72'][self.index]
            for x in range(0,1600,50):fill(b,x,0,1,726,'#132034')
            for y in range(0,726,50):fill(b,0,y,1600,1,'#132034')
            ink(b,58,72,'AIR    /    '+('ORBIT' if self.index else 'GALLERY'),34,color)
            ink(b,1290,72,'WINDOW   0'+str(self.index+1),26,'#b5c5d8')
            if self.index or (not self.opened and self.scroll==0):
                for j in range(38):
                    b.save()
                    b.translate(1140,377)
                    b.rotate(j*3+18)
                    cc=QColor(color)
                    cc.setAlpha(80+j*4)
                    b.setPen(QPen(cc,2.8))
                    b.drawEllipse(QRectF(-300,-105-j*1.9,600,210+j*3.8))
                    b.restore()
                ink(b,84,335,'ORBIT' if self.index else 'AIR',154)
                ink(b,88,426,'02   /   ВТОРОЕ ОКНО' if self.index else 'CONTROL',60,color)
                fill(b,95,505,550,98,color)
                ink(b,128,572,'ВЕРНУТЬСЯ   ←' if self.index else 'ОТКРЫТЬ    →',47,'#071120')
            else:
                for j in range(-4,11):
                    y=109+(j-self.scroll)*196
                    if y<0 or y>720:continue
                    slot=j%6
                    accents=['#7ceaff','#f6a672','#baa4ff','#7afabb','#ff96bd','#fff084']
                    fill(b,56,y,1488,174,'#172539')
                    fill(b,56,y,11,174,accents[slot])
                    ink(b,112,y+109,'0'+str(slot+1),58,accents[slot])
                    ink(b,300,y+109,['SPECTRUM','PULSE','NEON','VECTOR','PHASE','ORBIT'][slot],56)
                    for a in range(47):
                        v=16+96*abs(math.sin(a*.15+slot)*math.cos(.07*a+slot))
                        fill(b,870+a*13,y+87-v/2,7,v,accents[slot])
            b.end()
            self.cached=im
        g.drawImage(0,174,self.cached)
        x,y=self.xy()
        g.setPen(QPen(QColor('white'),5))
        g.drawEllipse(QPointF(x,y),23,23)
        g.setBrush(QColor(cyan))
        g.setPen(QPen(QColor('#071120'),3))
        g.drawEllipse(QPointF(x,y),12,12)
        g.end()
    def xy(self):
        pos=self.mapFromGlobal(QCursor.pos())
        return pos.x()*1600/self.width(),pos.y()*900/self.height()

class Studio(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('AIR CONTROL   /   Съёмка с размытием')
        self.setStyleSheet('QWidget{background:#0c111c;color:#ecf7ff;font:14pt "Segoe UI"} QPushButton{background:#77e6ff;color:#091020;font-weight:bold;border-radius:12px;padding:16px} QPushButton:disabled{background:#49596b}')
        self.setMinimumWidth(760)
        l=QVBoxLayout(self)
        l.setContentsMargins(24,20,24,20)
        l.addWidget(QLabel('A I R    /    СЪЁМКА       •       9:16       •       БЕЗ ЗВУКА'))
        self.preview=Feed()
        self.preview.demo=True
        self.preview.setMinimumSize(600,340)
        l.addWidget(self.preview,1)
        self.info=QLabel('Помести лицо и руку в кадр. Подготовь мышку.\nПосле старта — 5 секунд на подготовку, затем 37 секунд съёмки.\nСверху будут подсказки. F8 — стоп управления, Esc — закончить.')
        l.addWidget(self.info)
        self.info.setText('Лицо и фон размыты. На руках — графика трекинга. Звука нет.\nПосле нажатия — 8 секунд на подготовку, затем 37 секунд съёмки.\nСледуй подсказкам сверху. F8 — стоп управления, Esc — закончить.')
        self.go=QPushButton('Старт   •   дубль 2   /   с размытием')
        self.go.setEnabled(False)
        self.go.clicked.connect(self.begin)
        l.addWidget(self.go)
        self.running=False
        self.done=False
        self.last=0
        self.cfg=defaults()
        self.cfg['clickMode']=4
        self.engine=Engine()
        self.mouse=Pointer()
        self.deck=[Deck(i) for i in range(2)]
        self.phase=-1
        self.stage=-1
        self.counter=''
        self.progress=0
        self.prompt='Приготовься'
        self.clicked=self.wheeled=self.switched=self.stopped=False
        self.cfg['rules']={k:v for k,v in self.cfg['rules'].items() if v[0] in ('move','click','scroll','next','prev')}
        self.cam=Capture()
        self.cam.index=0
        self.net=Vision()
        self.net.mode=2
        self.net.cam=self.cam
        for t in [self.cam,self.net]:
            t.error.connect(self.failure)
            t.start()
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(10)
        self.hot=ctypes.windll.user32.RegisterHotKey(wt.HWND(int(self.winId())),62,0x4000,0x77)
        self.folder=root/('private-'+time.strftime('%H%M%S'))
        self.n=0
        self.q=Queue(15)
        self.writer=None
    def failure(self,s):
        self.info.setText(s)
        print(s,flush=True)
        if self.running:self.finish()
    def nativeEvent(self,typ,msg):
        m=wt.MSG.from_address(int(msg))
        if m.message==0x312 and m.wParam==62:
            self.stopped=True
            return True,0
        return super().nativeEvent(typ,msg)
    def begin(self):
        if self.running or self.done:return
        if not self.hot or clock()-self.last>.4:
            self.info.setText('Проверь камеру и доступность F8')
            return
        self.folder.mkdir()
        self.writer=Thread(target=saveframes,args=(self.q,self.folder))
        self.writer.start()
        self.running=True
        self.t0=clock()+8
        self.prev=-1
        self.hide()
        for d in reversed(self.deck):
            d.showFullScreen()
            d.raise_()
            d.activateWindow()
        print('READY',self.folder,flush=True)
    def tick(self):
        now=clock()
        if self.running:
            t=now-self.t0
            if t>=ends[-1] or now-self.last>2:return self.finish()
            self.stage=int(np.searchsorted(ends,t,side='right')) if t>=0 else -1
            if self.stage!=self.phase:
                self.phase=self.stage
                self.engine=Engine()
                print('STAGE',self.stage,flush=True)
            self.prompt=plan[self.stage][1] if t>=0 else 'Приготовь мышку  •  Esc — стоп'
            self.counter=str(math.ceil(ends[self.stage]-t if t>=0 else -t))
            self.progress=max(0,t/ends[-1])
            if self.stopped:self.prompt='Управление остановлено  •  Esc — завершить'
            for d in self.deck:d.update()
        r=self.net.result
        if not r or self.last==r[0]:return
        ts,f,hs,width,flow,face=r
        self.last=ts
        f=private_frame(f,hs)
        self.preview.face=None
        self.preview.push(f,hs,'',flow)
        if not self.running:
            self.go.setEnabled(bool(self.hot))
            if not self.hot:self.info.setText('F8 занята. Закрой AIR CONTROL и открой съёмку заново.')
            return
        if t<0:return
        active=app.activeWindow()
        if active not in self.deck:return
        if active.index==1:self.switched=True
        if not self.stopped and now-ts<.16:
            if 2<=self.stage<=5 and not flow:
                k,ev,_=self.engine.feed(hs,ts,self.cfg)
                if ev:
                    a,arg=ev
                    try:
                        if a=='move' and self.stage in (2,3):
                            execute((a,[min(.93,max(.07,arg[0])),min(.93,max(.26,arg[1]))]))
                        elif a=='click' and self.stage==3 and not self.clicked:execute(ev)
                        elif a=='scroll' and self.stage==4:execute(ev)
                        elif a in ('next','prev') and self.stage==5 and not self.switched:
                            execute(('next',''))
                            self.switched=True
                    except Exception as e:print(repr(e),flush=True)
            if self.stage==6 and face:
                if self.mouse.center is None:self.mouse.center=angles(face)
                pos=self.mouse.head(face,self.cfg)
                execute(('move',[min(.95,max(.05,pos[0])),min(.94,max(.27,pos[1]))]))
        if t-self.prev<.035 or self.q.full():return
        # Capture only the two presentation windows, excluding the prompt bar.
        screen=active.screen()
        area=active.rect()
        off=round(area.height()*174/900)
        shot=active.grab(QRect(0,off,area.width(),area.height()-off))
        if shot.isNull():return
        im=shot.toImage().scaledToWidth(960,Qt.FastTransformation)
        xy=active.xy()
        flags=[self.clicked,self.wheeled,active.index,self.stopped]
        self.q.put_nowait((self.n,t,f,hs,bool(face),self.stage,im,xy,flags))
        self.n+=1
        self.prev=t
    def finish(self):
        if self.done:return
        self.done=True
        self.timer.stop()
        self.running=False
        for d in self.deck:d.hide()
        for t in [self.net,self.cam]:t.requestInterruption()
        for t in [self.net,self.cam]:t.wait()
        if self.writer:
            self.q.put(None)
            self.writer.join()
        if self.hot:ctypes.windll.user32.UnregisterHotKey(wt.HWND(int(self.winId())),62)
        print('DONE',self.n,flush=True)
        app.quit()
    def closeEvent(self,e):self.finish()

if __name__=='__main__':
    app=QApplication([])
    app.setQuitOnLastWindowClosed(False)
    studio=Studio()
    studio.resize(820,690)
    studio.show()
    app.aboutToQuit.connect(studio.finish)
    sys.exit(app.exec())


