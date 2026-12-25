from pathlib import Path
import json,sys,statistics
root=Path(__file__).parent
d=Path(sys.argv[1]) if len(sys.argv)>1 else sorted(root.glob('private-*/frames.jsonl'))[-1].parent
rows=[json.loads(s) for s in (d/'frames.jsonl').read_text().splitlines() if s.endswith(']')]
print(d,len(rows))
for i in range(8):
    a=[r for r in rows if r[4]==i]
    if not a:continue
    print(i,len(a),round(a[0][1],2),round(a[-1][1],2),'hands',sum(bool(r[2]) for r in a),'face',sum(bool(r[3]) for r in a),'flags',a[-1][-1],'x',round(min(r[5][0] for r in a)),round(max(r[5][0] for r in a)))
for j in range(4):
    print(j,next((r[1] for r in rows if r[-1][j]),None))


