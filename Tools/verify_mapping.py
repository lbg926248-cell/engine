import csv,struct,collections,os
from pathlib import Path
folder=Path(__file__).resolve().parent.parent
with (folder/'Blender'/'V8_零件索引.csv').open('r',encoding='utf-8-sig',newline='') as f:
    head,*rows=csv.reader(f)
with (folder/'V8Lab/Assets/Editor/V8.parts').open('rb') as f:
    def num():return struct.unpack('<i',f.read(4))[0]
    def word():return f.read(num()).decode()
    assert num()==82026
    table={}
    for n in range(num()):
        name=word()
        system,outer,cyl=num(),num(),num()
        joint=word()
        f.seek(num()*40,1)
        nv,ni=num(),num()
        f.seek(nv*28+ni*4,1)
        table[name,str(outer),str(cyl) if cyl else '',joint]=n
    assert len(table)==202 and not f.read()
for row in rows:
    key=(row[2],row[6],row[5],row[7] or '固定组件')
    row[9:]=['#'+str(table[key])]
head[9:]=['Unity 网格编号']
assert len({r[9] for r in rows})==202 and len({r[0] for r in rows})==2572
with (folder/'Blender'/'V8_零件索引.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(head);w.writerows(rows)
print(len(rows),len(table))
