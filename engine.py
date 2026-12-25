"""Stateful gesture interpretation. No desktop calls here."""
from math import dist

ACTIONS = {'move':'Курсор','click':'Левый клик','right':'Правый клик',
 'scroll':'Прокрутка','volume':'Громкость','prev':'Предыдущее окно',
 'next':'Следующее окно','min':'Свернуть окно','max':'Развернуть окно',
 'mute':'Вкл / выкл звук','play':'Пауза / пуск','keys':'Горячие клавиши',
 'macro':'Комбинация','app':'Запуск программы','off':'Без действия'}
DIR = {'':'Удержание','L':'Влево','R':'Вправо','U':'Вверх','D':'Вниз'}
DEFAULT = {'1000':'move','pinch':'click','0001':'right','1100':'scroll',
 '1110':'volume','1111L':'prev','1111R':'next','1111U':'max','1111D':'min'}
def defaults():
    return dict(speed=135,smooth=48,hold=350,confidence=70,camera=0,hand=0,
                rules={k:[a,''] for k,a in DEFAULT.items()})

def label(k):
    if k=='pinch': return 'Щипок'
    if not k: return 'Нет руки'
    names={'0000':'Кулак','1111':'Ладонь','1000':'Указательный',
           '0001':'Мизинец','1100':'Два пальца','1110':'Три пальца'}
    return names.get(k[:4],k[:4])+(' • '+DIR[k[4:]] if len(k)>4 else '')

def classify(p,latched=False):
    # XYZ in the same units. The PIP joint bends independently of wrist rotation.
    scale=max(dist(p[0],p[9]),dist(p[5],p[17]),1e-5)
    bits=''
    for i in (5,9,13,17):
        a,b,c=p[i],p[i+1],p[i+3]
        straight=dist(a,c)>.90*(dist(a,b)+dist(b,c))
        bits+=str(int(straight and dist(c,p[0])>dist(b,p[0])*1.10))
    if dist(p[4],p[8])/scale < (.43 if latched else .29) and bits[1:]=='000' and dist(p[8],p[0])>.86*scale:
        return 'pinch'
    return bits

def folded(p):
    # A bent index and at least two other folded fingers. Ignore thumb overlap.
    flags=[dist(p[0],p[i+2]) < .99*dist(p[0],p[i]) for i in (6,10,14,18)]
    return flags[0] and sum(flags)>=3

def action(c,k):
    mode=c.get('clickMode',4)
    if k=='0000' and mode==4:return 'click',''
    a,arg=c['rules'].get(k,('off',''))
    if mode==5 and a in ('click','right'):return 'off',''
    if k=='pinch' and a=='click' and mode!=0:return 'off',''
    return a,arg

class Engine:
    def __init__(self):
        self.identity=None
        self.wrist=None
        self.pose=''
        self.last=-100
        self.pos=None
        self.cool=0
        self.lock=False
        self.samples=[]
        self.can_close=False
    def feed(self,hands,t,c):
        # A second hand never takes over while the controlling hand is visible.
        valid=[h for h in hands if h[1]*100>=c['confidence'] and
               (not c['hand'] or h[0]==('','Right','Left')[c['hand']])]
        if t-self.last>.22:
            self.can_close=False
            self.identity=self.pos=None
            self.pose=''
            self.samples=[]
        # MediaPipe may assign the same side to two hands and reorder results.
        candidates=[h for h in valid if h[0]==self.identity]
        h=min(candidates,key=lambda v:dist(v[2][0][:2],self.wrist),default=None)
        if h and dist(h[2][0][:2],self.wrist)>.135:
            h=None
        if self.identity is None and valid:
            h=max(valid,key=lambda h:h[1])
            self.identity=h[0]
        if h is None:
            self.pose=''
            self.samples=[]
            return '',None,None
        side,score,p,x,y=h
        self.wrist=p[0][:2]
        self.last=t
        raw=classify(p,self.pose=='pinch')
        fist_mode=c.get('clickMode',4)==4
        if fist_mode and raw in ('0000','pinch'):
            if folded(p):raw='0000'
            elif raw=='0000':raw=''
        self.samples=(self.samples+[raw])[-3:]
        if self.samples.count(raw)<min(2,len(self.samples)): return self.pose,None,h
        wx,wy=p[0][:2]
        if self.pose!=raw:
            self.pose=raw
            self.start=t
            self.anchor=wx,wy
            self.axis=wy
            self.pos=None
            self.fired=False
        k=self.pose
        rules=c['rules']
        age=t-self.start
        if fist_mode:
            if k in ('1000','1111') and age>=.095 and not self.fired:
                self.can_close=True
            elif k=='0000':
                if self.can_close and age>=.085 and t>=self.cool:
                    self.can_close=False
                    self.fired=True
                    self.cool=t+.18
                    return k,('click',''),h
                return k,None,h
            elif k not in ('1000','1111') and age>.20:
                self.can_close=False
        if age>.14 and k!='pinch': self.lock=False
        if not k or self.fired or t<self.cool: return k,None,h
        dynamic=any(key.startswith(k) and key!=k for key in rules)
        if dynamic:
            dx,dy=wx-self.anchor[0],wy-self.anchor[1]
            if age>.85:
                self.start=t
                self.anchor=wx,wy
            elif age>.105 and max(abs(dx),abs(dy))>.165 and max(abs(dx),abs(dy))>1.45*min(abs(dx),abs(dy)):
                k+=('R' if dx>0 else 'L') if abs(dx)>abs(dy) else ('D' if dy>0 else 'U')
                self.fired=True
                self.can_close=False
            else: return k,None,h
        a,arg=action(c,k)
        event=None
        if a=='move' and age>=.065:
            if fist_mode and k=='1000' and dist(p[0],p[8])<1.17*dist(p[0],p[6]):
                return k,None,h
            v=[min(1,max(0,(i-.5)*c['speed']/100+.5)) for i in (x,y)]
            if self.pos:
                alpha=1-c['smooth']/100
                if dist(v,self.pos)<.004: return k,None,h
                v=[old+(new-old)*alpha for new,old in zip(v,self.pos)]
            self.pos=v
            event=a,v
        elif a in ('scroll','volume'):
            if age<.19: self.axis=wy
            elif abs(wy-self.axis)>.036:
                event=a,1 if wy<self.axis else -1
                self.axis=wy
                self.cool=t+.095
        elif a not in ('move','off') and (len(k)==5 or age>=(.10 if k=='pinch' and a=='click' else c['hold']/1000)):
            if not (k=='pinch' and self.lock):
                event=a,arg
                self.fired=True
                self.cool=t+.33
                self.lock=k=='pinch'
        return k,event,h

