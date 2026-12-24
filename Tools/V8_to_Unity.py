# Blender 5.3 pipeline. Run on V8_内部联动.blend with --background.
import bpy,re,struct,math,csv,collections,os
from pathlib import Path
from mathutils import Matrix
D=bpy.data
C=bpy.context
P=Path(bpy.data.filepath).parent
sc=next(s for s in D.scenes if '完整' in s.name)
C.window.scene=sc
sc.frame_set(1)
orig=next(c for c in sc.collection.children if '发动机总成' in c.name)
objs=sorted(orig.all_objects,key=lambda o:o.name)
parts=[o for o in objs if o.type in ('MESH','FONT')]
SYS=['总成控制','缸体与外壳','曲柄连杆机构','配气机构','正时传动','进排气系统','燃油供给','润滑系统','冷却系统','点火系统','电气与附件','紧固件']
codes=['REF','HSG','CRK','VLV','TIM','AIR','FUE','LUB','COL','IGN','AUX','FIX']
def collection(n,parent):
    c=D.collections.new(n)
    parent.children.link(c)
    return c
new=collection('V8 | 检修总成',sc.collection)
cover=collection('发动机外壳',new)
groups={};sub={};count=collections.Counter();rows=[];info={}
def ancestry(o):
    while o:
        yield o
        o=o.parent
def classify(o):
    n=re.sub(r'\.\d+$','',o.name)
    cc=[c.name for c in o.users_collection]
    c=next((a for a in cc if not a.startswith(('13','14'))),'')
    parent=' '.join(x.name for x in ancestry(o) if x!=o)
    pos=o.matrix_world.translation*1000
    x,y,z=pos
    bank=0
    if 'A 列' in c:bank=1
    if 'B 列' in c:bank=2
    def has(key):return re.search(key,n)!=None
    def cylof(row):return min(range(4),key=lambda i:abs(x-(-150+i*100+(10 if row==1 else -10))))+1+4*(row-1)
    cyl=0
    sid=1
    outer=True
    unit='缸体'
    if '活塞和连杆' in c:
        sid=2;outer=False
        cyl=int(re.search(r'第 (\d+) 缸',parent).group(1))
        unit='连杆' if '连杆' in parent else '活塞'
    elif '双凸轮轴与气门' in c:
        sid=3;outer=False
        if '凸轮轴' in parent:unit='进气凸轮轴' if '进气' in parent else '排气凸轮轴'
        else:
            cyl=cylof(bank)
            unit='进气门组' if '进气' in parent else '排气门组'
    elif c.startswith('11'):
        sid=2;outer=False;unit='曲轴'
    elif c.startswith('12'):
        outer=False
        if has('飞轮|启动齿圈|输出轴|平衡孔') or ('曲轴' in parent and x<0):
            sid=2;unit='飞轮'
        else:sid=4;unit='同步带与带轮'
    elif c.startswith('01'):
        if has('油底壳') or z<115:sid=7;unit='油底壳'
        else:unit='曲轴箱'
    elif c.startswith(('02','03')):
        if has('点火|火花塞|电极|高压帽|瓷套|接线端'):
            sid=9;unit='点火模块' if has('点火模块|高压帽|瓷套|接线端|点火塞套') else '火花塞' if has('火花塞|电极') else '点火线束'
            if unit!='点火线束':cyl=cylof(bank)
        elif has('机油口|机油盖|防滑滚花|标记'):sid=7;unit='加油口'
        elif has('排气|焊缝'):sid=5;unit='排气法兰'
        elif has('缸套|缸孔|水套|缸垫|缸体|水堵|封边'):
            unit='缸套及水套'
            if has('缸套|缸孔|缸垫结合面|水堵|封边'):cyl=cylof(bank)
        elif has('缸盖|凸轮床|密封垫'):unit='气缸盖'
        else:unit='气门室盖'
    elif c.startswith(('04','05')):
        sid=5;unit='排气歧管'
        if has('排气支管'):cyl=int(n.split()[-1])
    elif c.startswith('06'):
        bank=1 if y<0 else 2
        if has('谷底'):sid=1;unit='谷底盖板';bank=0
        elif has('喷油|燃油|油管|线束|接头'):
            sid=6;unit='燃油轨及油管' if not has('喷油') else '喷油器'
            if has('喷油'):cyl=cylof(bank)
        else:
            sid=5;unit='进气歧管'
            if not has('联动轴'):cyl=cylof(bank)
    elif c.startswith('07'):sid=1;unit='正时端盖'
    elif c.startswith('08'):
        if has('水泵|泵壳'):sid=8;unit='水泵'
        elif has('空调|压缩机'):sid=10;unit='压缩机'
        elif has('发电机|定子|散热格栅|整流器|后罩|接线|导线'):sid=10;unit='交流发电机'
        elif has('螺栓|垫圈|内六角') and x<250:
            sid=8 if abs(y)<85 else 10;unit='水泵' if sid==8 else '附件座'
        else:sid=10;outer=False;unit='附件带轮及传动带'
    elif c.startswith('09'):
        if has('冷却'):sid=8;unit='冷却管路'
        elif has('油|卡套|接头'):sid=7;unit='润滑管路及机油尺'
        else:unit='中央盖板'
    source=sid
    if has('六角螺栓|内六角|平垫圈|螺母|铆钉'):
        sid=11
    return (sid,bank,cyl,unit,outer,source)
def category(sid,outer,bank,cyl,unit):
    key=(sid,outer)
    if key not in groups:
        label='%02d %s'%(sid,SYS[sid])
        if sid in (10,11):label+=(' · 外部' if outer else ' · 传动')
        groups[key]=collection(label,cover if outer else new)
    g=groups[key]
    if sid==0:return g
    for tag in [('%s 列'%('A' if bank==1 else 'B')) if bank else '', '%02d 缸'%cyl if cyl else '',unit]:
        if not tag:continue
        if (g,tag) not in sub:
            name=(g.name.split(' · ')[0] if g!=groups[key] else codes[sid])+' · '+tag
            if cyl and tag==unit:name=codes[sid]+' %02d · '%cyl+unit
            elif bank and tag==unit:name=codes[sid]+(' A' if bank==1 else ' B')+' · '+unit
            sub[g,tag]=collection(name,g)
        g=sub[g,tag]
    return g
motions={}
for o in objs:
    if o.type=='EMPTY':
        category(0,False,0,0,'').objects.link(o)
        continue
    if o not in parts:continue
    sid,b,j,unit,outer,source=info[o]=classify(o)
    shell=category(sid,outer,b,j,unit)
    shell.objects.link(o)
    key='%s-%s'%(codes[sid],('C%02d'%j if j else ['ALL','A','B'][b]))
    count[key]+=1
    uid='%s-%03d'%(key,count[key])
    ctrl=next((a for a in ancestry(o) if a.animation_data and a.animation_data.action),None)
    motions[o]=ctrl
    o['part_id']=uid;o['system_id']=codes[sid];o['cylinder_id']=j;o['module']=unit
    o['bank']=['','A','B'][b];o['shell']=outer
    rows.append([uid,o.name,SYS[sid],unit,['','A','B'][b],j or '',int(outer),ctrl.name if ctrl else '',SYS[source]])
sc.collection.children.unlink(orig)
sc.name='03 | V8 检修总成'
C.view_layer.update()
assert set(new.all_objects)==set(objs)
assert all(sum(1 for o in parts if info[o][2]==k and o.name.startswith('点火模块'))==1 for k in range(1,9))
assert all(sum(1 for o in parts if info[o][2]==k and o.name.startswith('铝合金活塞裙'))==1 for k in range(1,9))
with (P/'V8_零件索引.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['ID','物体','系统','组件','缸列','缸号','外壳','动画节点','所属系统']);w.writerows(rows)
D.texts.new('课程展示 · 使用说明').write('03 场景按检修系统组织。发动机外壳的眼睛可隐藏外部组件。缸号沿飞轮端到皮带端排列，A 1–4，B 5–8。零件 ID 在自定义属性中。原剖视及特写场景继续引用相同零件。')
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(P/'V8_检修分组.blend'),compress=True)
# Only change evaluation in memory for the runtime mesh export
import numpy as np
for o in parts:
    for m in o.modifiers:
        if m.type=='BEVEL':
            if max(o.dimensions)<.065 or m.width<.0007:m.show_viewport=False
            else:m.segments=2
        if m.type=='WEIGHTED_NORMAL' and not o.modifiers[0].show_viewport:m.show_viewport=False
C.view_layer.update()
dg=C.evaluated_depsgraph_get()
batch=collections.defaultdict(list)
for o in parts:
    sid,b,j,unit,outer,source=info[o]
    ctrl=motions[o]
    # retain one batch per kinematic node, system and cylinder
    batch[(sid,outer,j,ctrl)].append(o)
nodes=list(dict.fromkeys(a for *_,a in batch if a))
tracks={o:[] for o in nodes}
for f in range(1,146):
    sc.frame_set(f)
    for o in nodes:
        p,q,k=o.matrix_world.decompose()
        tracks[o].append([p.x,p.z,p.y,-q.x,-q.z,-q.y,q.w,k.x,k.z,k.y])
sc.frame_set(1)
dg=C.evaluated_depsgraph_get()
tris=verts=0
output=P.parent/'V8Lab'/'Assets'/'Editor'/'V8.parts'
with output.open('wb') as file:
    def integer(i):file.write(struct.pack('<i',i))
    def string(s):
        a=s.encode('utf-8');integer(len(a));file.write(a)
    integer(82026);integer(len(batch))
    for (sid,outer,j,ctrl),oo in batch.items():
        string(SYS[sid]);integer(sid);integer(int(outer));integer(j)
        string(ctrl.name if ctrl else '固定组件')
        integer(145 if ctrl else 0)
        if ctrl:file.write(np.array(tracks[ctrl],dtype='<f4').tobytes())
        inv=ctrl.matrix_world.inverted_safe() if ctrl else Matrix.Identity(4)
        vbuf=[];ibuf=[];start=0
        for o in oo:
            ev=o.evaluated_get(dg)
            mesh=ev.to_mesh()
            if not mesh or not len(mesh.polygons):ev.to_mesh_clear();continue
            mesh.calc_loop_triangles()
            tr=inv@o.matrix_world
            v=np.empty(len(mesh.vertices)*3,dtype='f');mesh.vertices.foreach_get('co',v)
            L=len(mesh.loops)
            idx=np.empty(L,dtype='i');mesh.loops.foreach_get('vertex_index',idx)
            nor=np.empty(3*L,dtype='f');mesh.corner_normals.foreach_get('vector',nor)
            it=np.empty(3*len(mesh.loop_triangles),dtype='i');mesh.loop_triangles.foreach_get('loops',it)
            mat=mesh.materials[0] if mesh.materials else None
            rgb=list(mat.diffuse_color[:3]) if mat else [.48]*3
            metal=mat.metallic if mat else .2
            M=np.array(tr);pos=v.reshape(-1,3)[idx]@M[:3,:3].T+M[:3,3]
            norm=nor.reshape(-1,3)@np.array(tr.to_3x3().inverted_safe())
            norm/=np.maximum(1e-8,np.linalg.norm(norm,axis=1,keepdims=True))
            a=np.column_stack([pos[:,[0,2,1]],norm[:,[0,2,1]]]).astype('<f4')
            # merge corners only if position and split normal agree
            _,take,rev=np.unique(a.round(5),axis=0,return_index=True,return_inverse=True)
            a=a[take]
            col=np.clip(np.array([*rgb,metal])*255+.5,0,255).astype('u1')
            vbuf.append(np.concatenate([a.view('u1'),np.tile(col,(len(a),1))],axis=1))
            ibuf.append(rev.reshape(-1)[it.reshape(-1,3)[:,[0,2,1]]]+start)
            start+=len(a)
            ev.to_mesh_clear()
        vb=np.concatenate(vbuf);ib=np.concatenate(ibuf).astype('<i4')
        integer(len(vb));integer(ib.size)
        file.write(vb.tobytes());file.write(ib.tobytes())
        verts+=len(vb);tris+=len(ib)
print('Ready',len(parts),len(batch),len(nodes),verts,tris,output.stat().st_size)
