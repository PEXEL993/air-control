import sys, subprocess,zipfile,os
from pathlib import Path
from PIL import Image,ImageDraw
base=Path(__file__).resolve().parent
os.chdir(base)
im=Image.new('RGBA',(256,256))
d=ImageDraw.Draw(im)
d.rounded_rectangle((0,0,255,255),58,'#10151c')
for i in range(3):
    d.arc((30,30,226,226),i*120-20,i*120+83,'#85e4ff',9)
d.line([(69,180),(128,67),(186,180)],'#f5fcff',17)
d.ellipse((114,143,142,171),fill='#85e4ff')
im.save('air.ico')
mp=Path(sys.prefix)/'Lib/site-packages/mediapipe/modules'
args=[]
for folder in ['palm_detection','hand_landmark','face_detection','face_landmark']:
    args+=['--add-data',str(mp/folder)+';mediapipe/modules/'+folder]
subprocess.check_call([sys.executable,'-m','PyInstaller','-y','-w','--name','AirControl',
    '--icon','air.ico','--add-data','air.ico;.', '--exclude-module','jax','--exclude-module','scipy',
    '--exclude-module','IPython','--exclude-module','tkinter',*args,'main.py'])
if '--app' in sys.argv: sys.exit()
root=Path('dist/AirControl')
with zipfile.ZipFile('payload.zip','w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
    for f in root.rglob('*'):
        if f.is_file(): z.write(f,f.relative_to(root))
subprocess.check_call([os.environ['WINDIR']+r'\Microsoft.NET\Framework64\v4.0.30319\csc.exe',
    '/target:winexe','/platform:x64','/codepage:65001','/win32icon:air.ico',
    '/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll',
    '/resource:payload.zip,payload','/out:AirControl-Setup.exe','Setup.cs'])
