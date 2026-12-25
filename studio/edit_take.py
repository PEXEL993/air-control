from pathlib import Path
import sys,math,json,bisect,subprocess
from PySide6.QtGui import QGuiApplication,QImage,QPainter,QColor,QFont,QPen,QLinearGradient,QBrush,QPainterPath
from PySide6.QtCore import QRectF,QPointF,Qt
app=QGuiApplication([])
root=Path(__file__).parent
d=sorted(root.glob('private-*/frames.jsonl'))[-1].parent
rows=[json.loads(line) for line in (d/'frames.jsonl').read_text().splitlines()]
times=[r[1] for r in rows]
ice='#72edff'
white='#f3f8ff'
links=[(0,1),(0,5),(0,17),(5,9),(9,13),(13,17)]+[(k+i,k+i+1) for k in (1,5,9,13,17) for i in range(3)]
titles=['Мышь не нужна?','Камера видит руку','Веду пальцем','Сжимаю кулак','Листаю двумя','Свайп ладонью','Поворот головы','Попробовал бы?']
tags=['TEST','TRACKING','POINTER','CLICK','SCROLL','SWIPE','HEAD','AIR CONTROL']
def rect(x,y,w,h,col):
    g.fillRect(QRectF(x,y,w,h),QColor(col))
def text(x,y,s,size,col=white,mono=False,maxw=640):
    f=QFont('Consolas' if mono else 'Segoe UI')
    f.setBold(True)
    f.setPixelSize(size)
    g.setFont(f)
    if g.fontMetrics().horizontalAdvance(s)>maxw:
        f.setPixelSize(int(size*maxw/g.fontMetrics().horizontalAdvance(s)))
        g.setFont(f)
    g.setPen(QColor(col))
    g.drawText(QPointF(x,y),s)
def render(t,i,age,ratio):
    global g
    j=max(0,min(len(rows)-1,bisect.bisect_right(times,t)-1))
    n,ts,hands,face,stage,cursor,flags=rows[j]
    frame=QImage(str(d/f'{n:04d}.jpg'))
    desktop=QImage(str(d/f'{n:04d}s.jpg'))
    out=QImage(720,1280,QImage.Format_RGB888)
    out.fill(QColor('#090f19'))
    g=QPainter(out)
    g.setRenderHint(QPainter.Antialiasing)
    g.setRenderHint(QPainter.SmoothPixmapTransform)
    g.drawImage(QRectF(0,0,720,540),frame)
    fade=QLinearGradient(0,0,0,542)
    for off,col in [(0,'#e408111f'),(.32,'#1008111f'),(.76,'#1508111f'),(1,'#ff090f19')]:fade.setColorAt(off,QColor(col))
    g.fillRect(QRectF(0,0,720,542),QBrush(fade))
    def pt(v):return QPointF(v[0]*720,v[1]*720)
    for side,score,p,x,y in hands:
        for tip in (4,8,12,16,20):
            prev=pt(p[tip])
            for z in range(1,10):
                if j-z<0 or t-times[j-z]>.48:break
                h=next((v for v in rows[j-z][2] if v[0]==side),None)
                if h is None:break
                cur=pt(h[2][tip])
                if (prev-cur).manhattanLength()>130:break
                g.setPen(QPen(QColor(102,229,255,140-z*13),max(1,9-z),Qt.SolidLine,Qt.RoundCap))
                g.drawLine(prev,cur)
                prev=cur
        for width,color in [(12,'#201bbcff'),(6,'#492bdcff'),(2.6,ice)]:
            g.setPen(QPen(QColor(color),width,Qt.SolidLine,Qt.RoundCap))
            for a,b in links:g.drawLine(pt(p[a]),pt(p[b]))
        g.setPen(Qt.NoPen)
        g.setBrush(QColor(white))
        for ix,v in enumerate(p):
            radius=6 if ix in (4,8,12,16,20) else 4
            g.drawEllipse(pt(v),radius,radius)
        g.setBrush(Qt.NoBrush)
        g.setPen(QPen(QColor(ice),2))
        g.drawEllipse(pt(p[8]),16,16)
    rect(36,39,267,51,'#bc09121c')
    text(50,74,'AIR  /  CONTROL',27,white,True)
    text(470,74,'WINDOWS',23,ice,True)
    rect(40,514,32,5,ice)
    text(86,525,tags[i],23,ice,True)
    text(38,603+max(0,16-age*100),titles[i],61,white,False,590)
    g.drawImage(QRectF(0,649,720,327),desktop)
    g.save()
    g.setClipRect(QRectF(0,649,720,327))
    def pos(r):return QPointF(r[5][0]*.45,649+(r[5][1]-174)*327/726)
    if i in (2,6):
        for z in range(1,min(9,j+1)):
            if rows[j-z][4]!=stage:break
            g.setPen(QPen(QColor(119,242,255,170-18*z),10-z,Qt.SolidLine,Qt.RoundCap))
            g.drawLine(pos(rows[j-z+1]),pos(rows[j-z]))
        g.setBrush(Qt.NoBrush)
        g.setPen(QPen(QColor(ice),2))
        radius=21+3*math.sin(9*t)
        g.drawEllipse(pos(rows[j]),radius,radius)
    g.restore()
    rect(0,647,720,2,'#345466')
    rect(0,976,720,2,'#345466')
    text(40,1038,'01' if not flags[2] else '02',28,ice,True)
    text(95,1038,'/    '+('GALLERY' if not flags[2] else 'ORBIT'),25,'#b4c6de',True)
    text(425,1038,'LIVE INPUT',23,'#b4c6de',True)
    rect(40,1082,590,4,'#283547')
    rect(40,1082,590*ratio,4,ice)
    for a in range(35):
        h=3+abs(math.sin(.47*a+t*3))*abs(math.cos(a*.28-t))*22
        rect(40+a*6,1140-h/2,3,h,'#4c687f')
    text(268,1148,'X %04d   Y %04d'%(cursor[0],cursor[1]),22,'#9bacc1',True)
    g.end()
    return out
if __name__=='__main__':
    timeline=json.loads((d/'cuts.json').read_text(encoding='utf-8-sig')) if (d/'cuts.json').exists() else [[r[4],r[1],s[1]] for r,s in zip(rows,rows[1:]) if 0<s[1]-r[1]<.5]
    if (d/'labels.json').exists():titles=json.loads((d/'labels.json').read_text(encoding='utf-8-sig'))
    duration=sum(b-a for i,a,b in timeline)
    total=round(duration*24)
    fn=root.parent/'outputs'/'AIR-CONTROL-TikTok.mp4'
    fn.parent.mkdir(exist_ok=True)
    proc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','24','-i','-','-an','-vcodec','libx264','-preset','veryfast','-threads','3','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(fn)],stdin=subprocess.PIPE)
    for z in range(total):
        pos=z/24
        for i,a,b in timeline:
            if pos<b-a:break
            pos-=b-a
        im=render(a+pos,i,pos,z/(total-1))
        proc.stdin.write(im.constBits())
    proc.stdin.close()
    assert proc.wait()==0
    print(fn,total)


