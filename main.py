import copy,ctypes
import sys,os,ctypes.wintypes as wt,json,subprocess
from pathlib import Path
import pyautogui as auto
from PySide6.QtWidgets import *
from PySide6.QtGui import QIcon
from PySide6.QtCore import QTimer,Qt
from PySide6.QtNetwork import QLocalServer,QLocalSocket
import hashlib
from engine import *
from vision import *
from editor import Editor,button,combo
from display import Feed
from macros import Recorder
from video import Movie
from datetime import datetime
from PySide6.QtCore import QStandardPaths
from PySide6.QtGui import QShortcut,QKeySequence
from face import Pointer,angles
user=ctypes.windll.user32
auto.PAUSE=.012
config=Path(os.environ['LOCALAPPDATA'])/'AirControl'/'settings.json'
test='--test' in sys.argv

def execute(event):
    a,arg=event
    if a=='move':
        x,y=arg
        if not user.SetCursorPos(round(x*(user.GetSystemMetrics(0)-1)),round(y*(user.GetSystemMetrics(1)-1))):
            raise OSError()
    elif a in ('click','right'):auto.click(button='left' if a=='click' else 'right')
    elif a=='scroll':auto.scroll(arg*2)
    elif a=='volume':auto.press('volumeup' if arg>0 else 'volumedown')
    elif a=='app':subprocess.Popen([arg],cwd=str(Path(arg).parent))
    else:
        keys={'prev':'alt+shift+tab','next':'alt+tab','min':'winleft+down','max':'winleft+up',
              'mute':'volumemute','play':'playpause','keys':arg}[a]
        auto.hotkey(*keys.split('+'),interval=.012)

style="""
QWidget{background:#101318;color:#eaf1f8;font:10pt "Segoe UI"}
QLabel{background:transparent}
QLabel#logo{font:700 17pt "Segoe UI";letter-spacing:3px}
QLabel#meta{color:#8e9dae;font:10pt Consolas}
QLabel#metric{font:600 17pt Consolas;color:#94e6ff}
QLabel#section{font:600 12pt "Segoe UI"}
QFrame#card{background:rgba(31,38,47,210);border:1px solid #303a46;border-radius:16px}
QPushButton,QComboBox,QLineEdit,QListWidget{background:#242d38;border:1px solid #34404d;padding:8px 13px;border-radius:9px}
QPushButton:hover,QComboBox:hover{background:#344353;border-color:#58758b}
QPushButton:checked,QPushButton#primary{background:#92e3ff;color:#081822;font-weight:600}
QPushButton#primary:hover{background:#c4f1ff}
QPushButton#stop{background:#ffb5a7;color:#220d0c;font-weight:600}
QPushButton:disabled,QLineEdit:disabled{color:#72808c}
QSlider::groove:horizontal{height:4px;background:#3c4855;border-radius:2px}
QSlider::sub-page:horizontal{background:#82dafa}
QSlider::handle:horizontal{background:#d6f4ff;width:14px;margin:-5px 0;border-radius:7px}
QListWidget::item{padding:9px}
QListWidget::item:selected,QMenu::item:selected{background:#345264;color:white}
QMenu::item{padding:9px 24px}
"""
def lab(s,name='meta'):
    v=QLabel(s)
    v.setObjectName(name)
    return v

def card(parent):
    box=QFrame()
    box.setObjectName('card')
    layout=QVBoxLayout(box)
    layout.setContentsMargins(17,12,17,12)
    parent.addWidget(box)
    return layout

class Window(QWidget):
    armed=False
    cam=net=None
    last=0
    count=0
    start=0
    ready=False
    quitting=False
    def __init__(self):
        super().__init__()
        self.cfg=defaults()
        if config.exists() and not test:
            try:
                self.cfg.update(json.loads(config.read_text(encoding='utf8')))
            except (ValueError,OSError):pass
        self.setWindowTitle('AIR CONTROL')
        self.resize(1110,740)
        self.engine=Engine()
        self.pointer=Pointer()
        self.recorder=None
        self.queue=[]
        self.latest=None
        self.mode=self.cfg.get('mode',0)
        self.clickMode=self.cfg.get('faceClick',2) if self.mode==1 else self.cfg.get('handClick',4)
        self.cfg['clickMode']=self.clickMode
        self.movie=None
        self.setWindowTitle('AIR CONTROL  2.2')
        body=QVBoxLayout(self)
        body.setContentsMargins(24,18,24,16)
        body.setSpacing(15)
        top=QHBoxLayout()
        body.addLayout(top)
        mark=QLabel()
        mark.setPixmap(app.windowIcon().pixmap(46,46))
        top.addWidget(mark)
        top.addWidget(lab(' AIR CONTROL','logo'))
        top.addStretch()
        self.status=lab('●  ПРОСМОТР')
        top.addWidget(self.status)
        self.demo=button('✧   Демо',self.studio)
        self.demo.setCheckable(True)
        top.addWidget(self.demo)
        top.addWidget(button('Редактор жестов',self.edit))
        self.power=button('Включить управление',self.toggle,'primary')
        top.addWidget(self.power)
        mid=QHBoxLayout()
        mid.setSpacing(16)
        body.addLayout(mid,1)
        left=QVBoxLayout()
        mid.addLayout(left,1)
        self.feed=Feed()
        self.feed.mode=self.mode
        controls=QHBoxLayout()
        self.source=combo(['Руки','Лицо','Руки + лицо'])
        self.source.setCurrentIndex(self.mode)
        self.source.currentIndexChanged.connect(self.sourceChange)
        self.clickBox=combo(['Щипок','Пауза 0,85 с','Пауза 1,35 с','Открыть рот','Кулак • ЛКМ','Без кликов'])
        self.updateClicks()
        self.clickBox.setCurrentIndex(self.clickMode)
        self.clickBox.currentIndexChanged.connect(self.setClick)
        self.zero=button('Центр лица',self.centerFace)
        self.zero.setEnabled(self.mode==1)
        self.vertical=button('9:16',self.portrait)
        self.vertical.setCheckable(True)
        self.film=button('●  F9',self.filming)
        self.film.setToolTip('Начать / завершить запись MP4 9:16 без звука')
        self.shortcut=QShortcut(QKeySequence('F9'),self)
        self.shortcut.activated.connect(self.filming)
        for widget in [self.source,self.clickBox,self.zero,button('Комбинации',self.record),self.vertical,self.film]:controls.addWidget(widget)
        left.addLayout(controls)
        left.addWidget(self.feed,1)
        metrics=QHBoxLayout()
        left.addLayout(metrics)
        self.stats=[]
        for title in ['FPS','ЗАДЕРЖКА','РУКИ','ЖЕСТ¹']:
            c=card(metrics)
            c.addWidget(lab(title))
            val=lab('—','metric')
            self.stats.append(val)
            c.addWidget(val)
        side=QWidget()
        side.setFixedWidth(302)
        mid.addWidget(side)
        right=QVBoxLayout(side)
        right.setContentsMargins(0,0,0,0)
        right.setSpacing(12)
        live=card(right)
        live.addWidget(lab('01   /   КОМАНДА'))
        self.commandLabel=lab('Ожидание','section')
        live.addWidget(self.commandLabel)
        self.info=lab('Поднесите руку к камере')
        live.addWidget(self.info)
        cal=card(right)
        cal.addWidget(lab('02   /   КАЛИБРОВКА'))
        self.hand=combo(['Автовыбор руки','Правая рука','Левая рука'])
        self.hand.setCurrentIndex(self.cfg['hand'])
        self.hand.currentIndexChanged.connect(lambda i:self.change('hand',i))
        cal.addWidget(self.hand)
        for key,title,lo,hi,unit in [('speed','Чувствительность',80,240,'%'),('smooth','Сглаживание',0,90,'%'),
                ('hold','Удержание',200,1000,' мс'),('confidence','Порог стороны руки',50,98,'%')]:
            row=QHBoxLayout()
            row.addWidget(QLabel(title))
            row.addStretch()
            value=lab(str(self.cfg[key])+unit)
            row.addWidget(value)
            cal.addLayout(row)
            slider=QSlider(Qt.Horizontal)
            slider.setRange(lo,hi)
            slider.setValue(self.cfg[key])
            slider.valueChanged.connect(lambda n,k=key,v=value,u=unit:(v.setText(str(n)+u),self.change(k,n)))
            cal.addWidget(slider)
        cal.addStretch()
        self.helpClick=lab('')
        cal.addWidget(self.helpClick)
        self.updateClicks()
        cameraBox=card(right)
        cameraBox.addWidget(lab('03   /   ВИДЕОПОТОК'))
        row=QHBoxLayout()
        self.device=combo(['Камера '+str(i) for i in range(8)])
        self.device.setCurrentIndex(self.cfg['camera'])
        self.device.currentIndexChanged.connect(self.switch)
        row.addWidget(self.device)
        row.addWidget(button('Обновить',self.restart))
        cameraBox.addLayout(row)
        self.quality=lab('AUTO   /   CPU')
        cameraBox.addWidget(self.quality)
        self.cameraSwitch=button('Выключить камеру',self.toggleCamera)
        cameraBox.addWidget(self.cameraSwitch)
        foot=QHBoxLayout()
        foot.addWidget(lab('F8  СТОП    /    F11  ПОЛНЫЙ ЭКРАН'))
        self.background=button('В трей',self.toTray)
        foot.addWidget(self.background)
        self.closeOption=QCheckBox('× в трей')
        self.closeOption.setToolTip('Если выключено, крестик полностью завершает AIR CONTROL')
        self.closeOption.setChecked(self.cfg.get('closeToTray',False))
        self.closeOption.toggled.connect(self.rememberClose)
        foot.addWidget(self.closeOption)
        foot.addStretch()
        foot.addWidget(lab('¹ Совпадения позы за 8 кадров'))
        body.addLayout(foot)
        self.chrome=[side]+[row.itemAt(i).widget() for row in (top,foot,metrics,controls) for i in range(row.count()) if row.itemAt(i).widget()]
        self.history=[]
        self.tray=QSystemTrayIcon(app.windowIcon(),self)
        menu=QMenu(self)
        menu.addAction('Открыть',self.restore)
        self.trayPower=menu.addAction('Включить управление',self.toggle)
        self.cameraAction=menu.addAction('Выключить камеру',self.toggleCamera)
        menu.addAction('Выход',self.quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda reason:self.restore() if reason in (QSystemTrayIcon.Trigger,QSystemTrayIcon.DoubleClick) else None)
        self.tray.messageClicked.connect(self.restore)
        self.stylePower()
        if not test:self.tray.show()
        self.hot=False
        if not test:
            self.hot=bool(user.RegisterHotKey(wt.HWND(int(self.winId())),52,0x4000,0x77))
        self.timer=QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.tick)
        self.timer.start(9)
        self.saveTimer=QTimer(self)
        self.saveTimer.setSingleShot(True)
        self.saveTimer.timeout.connect(self.save)
        if not test:self.restart()
    def change(self,k,v):
        self.stop()
        self.cfg[k]=v
        self.saveTimer.start(350)
    def save(self):
        if test:return
        try:
            config.parent.mkdir(exist_ok=True,parents=True)
            tmp=config.with_suffix('.tmp')
            tmp.write_text(json.dumps(self.cfg,ensure_ascii=False),encoding='utf8')
            tmp.replace(config)
        except OSError:self.feed.notify('Ошибка сохранения')
    def switch(self,i):
        self.change('camera',i)
        self.restart()
    def shutdown(self):
        for th in [self.net,self.cam]:
            if th:th.requestInterruption()
        for th in [self.net,self.cam]:
            if th:th.wait()
        self.net=self.cam=None
    def toggleCamera(self):
        self.cfg['cameraOff']=not self.cfg.get('cameraOff',False)
        self.save()
        self.restart()
    def restart(self):
        self.finishMovie()
        self.stop()
        self.shutdown()
        self.feed.data=None
        self.latest=self.feed.face=self.feed.pointer=None
        self.feed.paths.clear()
        self.feed.sparks.clear()
        self.feed.message='Запуск камеры…'
        self.feed.update()
        self.ready=False
        self.last=0
        self.start=clock()
        self.count=0
        off=self.cfg.get('cameraOff',False)
        title='Включить камеру' if off else 'Выключить камеру'
        self.cameraSwitch.setText(title)
        self.cameraAction.setText(title)
        self.power.setEnabled(not off)
        self.trayPower.setEnabled(not off)
        for val in self.stats:val.setText('—')
        if off:
            self.feed.message='Камера выключена'
            self.commandLabel.setText('Пауза')
            self.info.setText('Камера выключена')
            self.quality.setText('OFF')
            self.feed.update()
            return
        self.cam=Capture()
        self.cam.index=self.cfg['camera']
        self.net=Vision()
        self.net.cam=self.cam
        self.net.mode=self.mode
        for th in [self.cam,self.net]:
            th.error.connect(self.error)
            th.start()
    def error(self,s):
        if self.sender() not in (self.net,self.cam):return
        self.finishMovie()
        self.stop()
        self.ready=False
        self.shutdown()
        self.feed.message=s[:180]
        self.feed.data=None
        self.feed.update()
        for v in self.stats:v.setText('—')
    def finishMovie(self):
        if self.movie:
            m=self.movie
            self.movie=None
            m.end=True
            m.wait()
            self.film.setText('●  F9')
            self.vertical.setEnabled(True)
            self.feed.recording=False
            if not m.failed and m.last>=0:self.feed.notify('MP4   /   Видео → AirControl')
    def filming(self):
        if self.movie:return self.finishMovie()
        if not self.ready or not self.feed.data:return
        root=Path(QStandardPaths.writableLocation(QStandardPaths.MoviesLocation))/'AirControl'
        try:root.mkdir(parents=True,exist_ok=True)
        except OSError:return self.feed.notify('Нет доступа к папке видео')
        if not self.vertical.isChecked():self.vertical.click()
        self.vertical.setEnabled(False)
        self.movie=Movie(str(root/datetime.now().strftime('AIR_%Y%m%d_%H%M%S_%f.mp4')))
        self.movie.error.connect(self.feed.notify)
        self.movie.start()
        self.feed.recording=True
        self.film.setText('■  F9')
        self.movie.capture(self.feed,clock())
    def portrait(self,on):
        self.feed.portrait=on
        if on and not self.demo.isChecked():self.demo.click()
    def sourceChange(self,i):
        self.mode=i
        self.feed.mode=i
        self.feed.face=self.latest=None
        self.pointer=Pointer()
        self.zero.setEnabled(i==1)
        self.change('mode',i)
        self.clickBox.setCurrentIndex(self.cfg.get('faceClick',2) if i==1 else self.cfg.get('handClick',4))
        self.updateClicks()
        self.restart()
    def updateClicks(self):
        for i in [0,4]:self.clickBox.model().item(i).setEnabled(self.mode!=1)
        self.clickBox.model().item(3).setEnabled(self.mode==1)
        if hasattr(self,'helpClick'):
            self.helpClick.setText({4:'Палец — курсор\nСожмите кулак — один клик',5:'Клики жестами выключены'}.get(self.clickMode,'F8 — остановить управление'))
    def setClick(self,i):
        if i==3 and self.mode!=1:
            self.clickBox.setCurrentIndex(0)
            self.feed.notify('Выберите режим «Лицо»')
            return
        if i==0 and self.mode==1:
            self.clickBox.setCurrentIndex(2)
            self.feed.notify('Щипок доступен в режиме рук')
            return
        self.clickMode=i
        self.cfg['faceClick' if self.mode==1 else 'handClick']=i
        self.updateClicks()
        self.change('clickMode',i)
    def centerFace(self):
        self.stop()
        if self.latest and self.ready:
            self.pointer.center=angles(self.latest)
            self.pointer.pos=None
            self.feed.notify('Центр лица сохранён')
        else:self.feed.notify('Посмотрите в камеру')
    def record(self):
        self.finishMovie()
        self.stop()
        dlg=Recorder(self)
        self.recorder=dlg
        if dlg.exec():self.change('macros',dlg.bank)
        self.recorder=None
        self.stop()
        dlg.deleteLater()
    def dispatch(self,event,now):
        a,arg=event
        if a=='macro':
            self.queue=copy.deepcopy(self.cfg.get('macros',{}).get(arg,[]))
            if self.queue:
                self.due=now+self.queue[0][0]/1000
                self.feed.notify('▶  '+arg)
            return
        execute(event)
        if a!='move':self.feed.notify(ACTIONS[a])
    def studio(self,on):
        self.stop()
        self.feed.demo=on
    def edit(self):
        self.finishMovie()
        self.stop()
        dlg=Editor(self)
        if dlg.exec():self.change('rules',dlg.rules)
        dlg.deleteLater()
    def toggle(self):
        if self.armed:return self.stop()
        if QApplication.activeModalWidget():return
        if not self.ready or clock()-self.last>.2:return self.notice('Нет свежего кадра')
        if not self.hot:return QMessageBox.warning(self,'F8','F8 занята. Освободите клавишу и перезапустите приложение.')
        if self.mode==1:
            if not self.latest:return self.notice('Лицо не найдено')
            if not self.pointer.center:self.centerFace()
        self.pointer.reset()
        self.armed=True
        self.engine=Engine()
        self.enableAt=clock()+1.4
        self.stylePower()
        self.notice('Старт через 1,4 с   •   F8 стоп')
    def notice(self,text):
        if not self.isVisible() or self.isMinimized():
            self.tray.showMessage('AIR CONTROL',text)
        else:self.feed.notify(text)
    def stylePower(self):
        self.status.setText('●  АКТИВНО' if self.armed else '●  ПРОСМОТР')
        self.power.setText('Стоп    F8' if self.armed else 'Включить управление')
        self.power.setObjectName('stop' if self.armed else 'primary')
        self.power.style().polish(self.power)
        self.tray.setToolTip('AIR CONTROL  /  '+self.status.text())
        self.trayPower.setText('Остановить управление    F8' if self.armed else 'Включить управление')
    def stop(self):
        if self.armed and not self.quitting:self.notice('Управление выключено')
        self.queue=[]
        self.pointer.reset()
        if self.recorder and self.recorder.active:self.recorder.toggle()
        self.armed=False
        self.engine=Engine()
        self.history=[]
        self.stylePower()
    def tick(self):
        if self.armed and user.GetAsyncKeyState(0x77)&0x8000:self.stop()
        if not self.net:return
        now=clock()
        if self.last and now-self.last>.8 and self.ready:
            self.stop()
            self.ready=False
            self.feed.data=None
            self.feed.message='Ожидание видеопотока…'
            self.feed.update()
        r=self.net.result
        if r is None or self.last==r[0]:return
        ts,f,hands,width,flow,face=r
        lag=now-ts
        if lag>.16:
            # Drop stale frames. Do not dispatch or advance gesture timers on them.
            if self.queue:self.stop()
            return
        if self.last and ts-self.last>.22:
            self.engine=Engine()
            self.pointer.reset()
            self.history=[]
        self.latest=face
        self.feed.face=face
        self.last=ts
        self.ready=True
        self.count+=1
        if now-self.start>=.7:
            self.stats[0].setText(f'{self.count/(now-self.start):.1f}')
            self.count=0
            self.start=now
        state=copy.copy(self.engine) if flow else self.engine
        k,event,h=state.feed(hands,ts,self.cfg)
        if not flow:
            self.history=(self.history+[state.samples[-1]])[-8:] if h else []
        if flow and event and event[0]=='move' and k==self.engine.pose:
            self.engine.pos=state.pos
        elif flow:event=None
        pos=None
        if self.mode==1:
            pos=self.pointer.head(face,self.cfg)
            event=('move',pos) if pos else None
        elif k and self.cfg['rules'].get(k,[''])[0]=='move' and h:
            pos=state.pos
        if pos and not flow and self.pointer.click(pos,face,ts,self.clickMode):
            event=('click','')
        elif not pos and not flow:self.pointer.reset()
        self.feed.pointer=pos
        self.feed.progress=self.pointer.progress
        if self.recorder and self.recorder.active and event and not flow:
            self.recorder.capture(event,now)
        if self.armed and now<self.enableAt:
            self.pointer.reset()
            self.engine=Engine()
            event=None
        if self.armed and (self.queue or event):
            try:
                if self.queue:
                    if now>=self.due:
                        _,a,v=self.queue.pop(0)
                        self.dispatch((a,v),now)
                        if self.queue:self.due=now+self.queue[0][0]/1000
                        else:
                            self.stop()
                            self.feed.notify('Комбинация завершена')
                elif not flow or event[0]=='move':self.dispatch(event,now)
            except Exception:
                self.stop()
                self.feed.notify('Команда отменена')
        if self.isVisible() and not self.isMinimized():
            self.stats[1].setText(f'{lag*1000:.0f} мс')
            self.stats[2].setText(str(len(hands))+' / 2')
            self.stats[3].setText(f'{self.history.count(state.pose)*100/len(self.history):.0f} %' if h and self.history else '—')
            self.quality.setText(f'AUTO   /   {width} PX   /   CPU')
            a=action(self.cfg,k)[0]
            self.commandLabel.setText('Свайп ладонью' if k=='1111' and a=='off' else ACTIONS[a] if h else 'Ожидание')
            self.info.setText(('Правая' if h[0]=='Right' else 'Левая')+f' {h[1]:.0%}   /   '+('Трекинг' if flow else 'MediaPipe') if h else 'Поднесите руку к камере')
            if self.mode==1:
                self.commandLabel.setText('Курсор • лицо' if pos else 'Центр лица' if face else 'Ожидание лица')
                self.info.setText('468 точек  /  '+self.clickBox.currentText() if face else 'Посмотрите в камеру')
                self.stats[3].setText(f'{self.pointer.progress:.0%}')
            if self.queue:self.commandLabel.setText('Шагов осталось • '+str(len(self.queue)))
            self.feed.push(f,hands,k,flow)
            if self.movie:self.movie.capture(self.feed,now)
        elif self.movie:self.finishMovie()
    def nativeEvent(self,typ,msg):
        m=wt.MSG.from_address(int(msg))
        if m.message==0x312 and m.wParam==52:
            self.stop()
            return True,0
        return super().nativeEvent(typ,msg)
    def keyPressEvent(self,e):
        if e.key()==Qt.Key_F8:self.stop()
        elif e.key()==Qt.Key_F11 or (self.isFullScreen() and e.key()==Qt.Key_Escape):
            for widget in self.chrome:widget.setVisible(self.isFullScreen())
            if self.isFullScreen():
                self.showNormal()
            else:self.showFullScreen()
        else:super().keyPressEvent(e)
    def restore(self):
        if self.quitting:return
        for widget in self.chrome:widget.show()
        self.showNormal()
        self.raise_()
        self.activateWindow()
        modal=QApplication.activeModalWidget()
        if modal:
            modal.raise_()
            modal.activateWindow()
    def rememberClose(self,checked):
        self.cfg['closeToTray']=checked
        self.save()
    def toTray(self):
        self.finishMovie()
        if not self.tray.isVisible() or not QSystemTrayIcon.isSystemTrayAvailable():
            self.showMinimized()
            return
        self.hide()
        mode='Управление активно. F8 — стоп.' if self.armed else 'Управление выключено.'
        self.tray.showMessage('AIR CONTROL',mode+' Для возврата нажмите значок или откройте ярлык.')
    def closeEvent(self,e):
        if self.closeOption.isChecked() and not self.quitting:
            e.ignore()
            self.toTray()
        else:
            e.accept()
            self.quit()
    def quit(self):
        if self.quitting:return
        self.quitting=True
        self.timer.stop()
        self.stop()
        self.finishMovie()
        self.save()
        self.shutdown()
        self.tray.hide()
        if self.hot:user.UnregisterHotKey(wt.HWND(int(self.winId())),52)
        app.quit()

def single_instance(application,name):
    server=QLocalServer(application)
    server.setSocketOptions(QLocalServer.UserAccessOption)
    # Windows allows parallel named pipe listeners. Elect a single owner first.
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.CreateMutexW.restype=wt.HANDLE
    kernel.CreateMutexW.argtypes=[ctypes.c_void_p,wt.BOOL,wt.LPCWSTR]
    ctypes.set_last_error(0)
    handle=kernel.CreateMutexW(None,False,'Local\\'+name)
    exists=ctypes.get_last_error()==183
    if not handle:raise ctypes.WinError(ctypes.get_last_error())
    application.instanceMutex=handle
    if exists:
        client=QLocalSocket()
        for _ in range(30):
            client.connectToServer(name)
            if client.waitForConnected(100):
                client.disconnectFromServer()
                return None
            client.abort()
            time.sleep(.1)
        raise RuntimeError('Не удалось открыть работающее окно AIR CONTROL.')
    if not server.listen(name):raise RuntimeError(server.errorString())
    return server

def bind_restore(server,window):
    def wake():
        while server.hasPendingConnections():
            sock=server.nextPendingConnection()
            sock.deleteLater()
        window.restore()
    server.newConnection.connect(wake)
    if server.hasPendingConnections():wake()

if __name__=='__main__':
    app=QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setStyle('Fusion')
    app.setStyleSheet(style)
    app.setWindowIcon(QIcon(str(Path(__file__).with_name('air.ico'))))
    if not test:
        key=hashlib.sha256(str(config).encode()).hexdigest()[:20]
        server=single_instance(app,'AirControl-'+key)
        if server is None:sys.exit(0)
    win=Window()
    if not test:bind_restore(server,win)
    app.aboutToQuit.connect(win.quit)
    if test:
        import numpy as np
        with model() as net:
            frame=cv2.imread(sys.argv[2]) if len(sys.argv)>2 else np.zeros((480,640,3),np.uint8)
            hs=detect(net,frame,512)
            from face import mesh,detect_face
            with mesh() as face_net:win.feed.face=detect_face(face_net,frame)
            print(len(win.feed.face or [])) if sys.stdout else None
            Recorder(win).grab().save('recorder.png')
            win.demo.click()
            win.feed.push(frame,hs,win.engine.feed(hs,clock(),win.cfg)[0],False)
            win.grab().save('preview.png')
            Editor(win).grab().save('editor.png')
            Path('report.txt').write_text(str(([classify(h[2]) for h in hs],len(win.feed.face or []))))
        sys.exit(0)
    win.show()
    sys.exit(app.exec())



