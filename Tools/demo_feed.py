"""可选的本机数据源示例，使用 Python 3 标准库。在 Unity 里选“本地流”查看。"""
import json, math, time
from pathlib import Path
target=Path(__file__).with_name('V8_feed.json')
tmp=target.with_suffix('.demo.tmp')
if target.exists():
    try:
        if json.loads(target.read_text(encoding='utf-8')).get('source')!='course-demo':
            raise ValueError()
    except Exception:
        raise SystemExit('此目录有其他来源的数据文件，演示程序没有覆盖它。')
start=last=time.monotonic()
angle=0.0
print('演示数据写入',target,'。在检修台选择“本地流”。Ctrl+C 停止。')
while True:
    now=time.monotonic()
    t=now-start
    rpm=1580+650*math.sin(t*.55)
    angle=(angle+rpm*.1*(now-last))%720
    last=now
    sample=dict(source='course-demo',rpm=round(rpm,1),coolantC=round(87+3*math.cos(t*.3),2),
                oilKPa=round(170+rpm*.067,1),angle720=round(angle,3)%720,
                fault=1 if t%16>=10 else 0,badCylinder=6)
    tmp.write_text(json.dumps(sample),encoding='utf-8')
    try: tmp.replace(target)
    except PermissionError: pass
    time.sleep(.05)
