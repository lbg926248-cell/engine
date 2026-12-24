# Blender 5.3 • 90 degree V8 • dimensions in mm
import bpy, math, sys, os
from math import pi, tau, sin, cos, atan2, acos
from mathutils import Vector as V
from pathlib import Path
D=bpy.data
C=bpy.context
S=C.scene
folder=Path(__file__).resolve().parent.parent/'Blender'
def option(obj,key,choice):
    choices=[p.identifier for p in obj.bl_rna.properties[key].enum_items]
    setattr(obj,key,next(p for p in choices if p==choice))
if bpy.data.filepath or (bpy.data.is_dirty and not bpy.app.background) or set(S.objects.keys())!={'Cube','Camera','Light'} or len(S.objects['Cube'].data.vertices)!=8:
    raise RuntimeError('Please use a fresh Blender scene')
for o in list(S.objects): D.objects.remove(o,do_unlink=True)
S.name='V8   /   90° 八缸汽车发动机'
main=S.collection.children[0]
main.name='V8   |   发动机总成'
X=V((1,0,0)); Y=V((0,1,0)); Z=V((0,0,1))
def mm(p):return V(p)*.001
def group(n,par=main):
    global G
    G=D.collections.new(n);par.children.link(G)
    return G
def paint(n,c,m,r,grain=0):
    a=D.materials.new(n);a.use_nodes=True
    a.diffuse_color=(*c,1);a.metallic=m;a.roughness=r
    tree=a.node_tree
    bs=next(x for x in tree.nodes if x.type=='BSDF_PRINCIPLED')
    for k,v in [(0,(*c,1)),(1,m),(2,r)]:bs.inputs[k].default_value=v
    if grain:
        co=tree.nodes.new('ShaderNodeTexCoord');co.location=(-880,0)
        noise=tree.nodes.new('ShaderNodeTexNoise');noise.location=(-630,0)
        noise.inputs['Scale'].default_value=1250;noise.inputs['Detail'].default_value=3
        bump=tree.nodes.new('ShaderNodeBump');bump.location=(-345,0)
        bump.inputs['Strength'].default_value=grain;bump.inputs['Distance'].default_value=.00021
        for i,j in [(co.outputs['Object'],noise.inputs[0]),(noise.outputs[0],bump.inputs['Height']),(bump.outputs[0],bs.inputs['Normal'])]:tree.links.new(i,j)
    return a
cast=paint('铸造铝合金',(.37,.412,.45),.78,.39,.38)
block=paint('石墨铸铁',(.093,.119,.141),.72,.4,.38)
titan=paint('钛灰',(.225,.255,.284),.83,.29)
silver=paint('精车铝',(.69,.74,.79),.9,.235)
chrome=paint('亮钢',(.8,.83,.87),.96,.15)
red=paint('朱红 • 砂纹烤漆',(.54,.014,.009),.34,.31,.26)
wine=paint('暗红 • 烤漆',(.21,.006,.005),.41,.32)
dark=paint('黑色阳极氧化',(.023,.033,.043),.68,.285)
black=paint('橡胶',(.009,.012,.016),.04,.5)
hole=paint('内腔',(.002,.003,.004),.04,.74)
gold=paint('香槟金 • 阳极氧化',(.76,.386,.087),.858,.26)
copper=paint('铜线圈',(.51,.132,.038),.83,.26)
bronze=paint('热色不锈钢',(.49,.32,.203),.88,.255)
heat=paint('回火色',(.18,.115,.15),.82,.32)
amber=paint('安全黄',(.98,.44,.008),.23,.25)
ivory=paint('瓷白',(.87,.88,.86),.14,.32)
blue=paint('接头 • 蓝',(.01,.116,.36),.67,.25)
G=main
def obj(n,d,p,m=None,axis=Z):
    o=D.objects.new(n,d);G.objects.link(o);o.location=mm(p)
    if m:d.materials.append(m)
    if V(axis)!=Z:o.rotation_euler=Z.rotation_difference(V(axis).normalized()).to_euler()
    if G!=studio and o!=root:o.parent=root
    return o
studio=None;root=None
root=obj('V8  |  整机控制 • 移动此项',None,(0,0,0));root.empty_display_size=.04
def mesh(n,v,f,p,m,b=0,axis=Z,smooth=False):
    d=D.meshes.new(n);d.from_pydata([mm(pt) for pt in v],[],f);d.update()
    o=obj(n,d,p,m,axis)
    if smooth:
        for poly in d.polygons:poly.use_smooth=True
        d.set_sharp_from_angle(angle=.68)
    if b:
        mod=o.modifiers.new('边缘圆角','BEVEL');mod.width=b*.001;mod.segments=3 if b<3 else 5
        mod.harden_normals=True
        wn=o.modifiers.new('加权法线','WEIGHTED_NORMAL');wn.keep_sharp=True
    return o
def walls(s,n,loop=False):
    return [(i*n+j,i*n+(j+1)%n,((i+1)%s)*n+(j+1)%n,((i+1)%s)*n+j) for i in range(s if loop else s-1) for j in range(n)]
def loft(n,p,layers,m,b=0):
    v=[]
    for z,w,h,r in layers:
        for i in range(4):
            a=i*pi/2
            for k in range(9):
                t=a+k*pi/16
                v.append(((w/2-r)*(1 if i in [0,3] else -1)+r*cos(t),(h/2-r)*(1 if i<2 else -1)+r*sin(t),z))
    return mesh(n,v,walls(len(layers),36)+[tuple(reversed(range(36))),tuple(range(len(v)-36,len(v)))],p,m,b,Z,True)
def box(n,p,d,m,b=1,r=0):
    w,h,t=d
    if r:return loft(n,p,[(-t/2,w,h,r),(t/2,w,h,r)],m,b)
    v=[(i*w/2,j*h/2,k*t/2) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    return mesh(n,v,walls(2,4)+[(3,2,1,0),(4,5,6,7)],p,m,b)
def lat(n,p,prof,m,ax=Z,b=0,N=64,loop=True):
    v=[(r*cos(t*tau/N),r*sin(t*tau/N),z) for r,z in prof for t in range(N)]
    f=walls(len(prof),N,loop)
    if not loop:f.extend([tuple(reversed(range(N))),tuple(range(len(v)-N,len(v)))])
    return mesh(n,v,f,p,m,b,ax,N>10)
def cyl(n,p,r,h,m,ax=Z,b=.6,N=48):
    return lat(n,p,[(r,-h/2),(r,h/2)],m,ax,b,N,False)
def ring(n,p,r,i,h,m,ax=Z,b=.45,N=64):
    return lat(n,p,[(r,-h/2),(r,h/2),(i,h/2),(i,-h/2)],m,ax,b,N)
def tor(n,p,r,s,m,ax=Z,N=48):
    return lat(n,p,[(r+s*cos(k*tau/10),s*sin(k*tau/10)) for k in range(10)],m,ax,0,N)
def rod(n,p,q,r,m,b=.45,N=32):
    vec=V(q)-V(p);return cyl(n,(V(q)+V(p))/2,r,vec.length,m,vec,b,N)
def bolt(p,ax=Z,r=5,m=silver):
    p=V(p);ax=V(ax)
    cyl('平垫圈',p+ax*r*.14,r*1.29,r*.28,titan,ax,.25,24)
    cyl('六角螺栓',p+ax*r*.64,r,r*.78,m,ax,.35,6)
    cyl('内六角',p+ax*r*1.033,r*.47,.09,dark,ax,.016,6)
def path(pts,steps=10):
    pts=list(map(V,pts));u=[2*pts[0]-pts[1]]+pts+[2*pts[-1]-pts[-2]]
    vv=[]
    for a,b,c,d in zip(u,u[1:],u[2:],u[3:]):
        for j in range(steps):
            t=j/steps;vv.append(b+(c-a)*t*.5+(2*a-5*b+4*c-d)*t*t*.5+(3*b-a-3*c+d)*t*t*t*.5)
    return vv+[pts[-1]]
def tube(n,pts,r,m,N=24,steps=10):
    v=path(pts,steps);u=(v[1]-v[0]).orthogonal().normalized();vs=[]
    for j,p in enumerate(v):
        w=(v[min(j+1,len(v)-1)]-v[max(j-1,0)]).normalized()
        y=w.cross(u).normalized();u=y.cross(w)
        for k in range(N):
            t=tau*k/N;vs.append(p-v[0]+r*(cos(t)*u+sin(t)*y))
    return mesh(n,vs,walls(len(v),N)+[tuple(reversed(range(N))),tuple(range(len(vs)-N,len(vs)))],v[0],m,0,Z,True)
def mark(n,txt,p,sz,m,rot=(0,0,0),space=1.1):
    d=D.curves.new(n,'FONT');d.body=txt;option(d,'align_x','CENTER');option(d,'align_y','CENTER')
    d.size=sz*.001;d.space_character=space;d.extrude=.00036;d.bevel_depth=.0001;d.bevel_resolution=2
    o=obj(n,d,p,m);o.rotation_euler=rot;return o
def polar(p,r,t):
    return V(p)+V((0,cos(t)*r,sin(t)*r))
def radial(n,p,t,d,m,b=1):
    o=box(n,p,d,m,b);o.rotation_euler.x=t;return o
from mathutils import Matrix,Euler
from math import sqrt,radians,asin,atan
whole=root
def parent(n,loc,angles=(0,0,0)):
    q=obj(n,None,loc);q.empty_display_size=.009;q.rotation_euler=angles
    return q
def rx(t):return Matrix.Rotation(t,3,'X')
def move_to(o,h):
    o.location-=h.location
    o.parent=h
def turn(h,ratio,offset=0):
    for frame in [1,145]:
        h.rotation_euler.x=offset+ratio*(frame-1)*pi/36
        h.keyframe_insert(data_path='rotation_euler',index=0,frame=frame)
    h.rotation_euler.x=offset
def keys(o,attr,idx,fx):
    for k in range(145):
        getattr(o,attr)[idx]=fx(k*pi/36)
        o.keyframe_insert(data_path=attr,index=idx,frame=k+1)
    getattr(o,attr)[idx]=fx(0)
def lin():
    for act in D.actions:
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for k in fc.keyframe_points:k.interpolation='LINEAR'
                        fc.update()
def gallery(n,w,d,z,h,inner,m,b=1.4):
    for sign in [-1,1]:
        box(n,(0,sign*(d/2+inner)/2,z),(w,d/2-inner,h),m,b)
        box(n+' • 端面',(sign*(w/2-4),0,z),(8,inner*2+1,h),m,b)
def cylinders():
    for x in bores:
        ring('湿式缸套',(x,0,280),46.5,42.2,124,titan,Z,.3,80)
        for zz,hh,rr,mat in [(272,108,96,block),(331,12,110,cast),(339,4,110,dark),(345,8,111,silver)]:
            # square-to-round deck and a machined bore
            vs=[];fs=[];N=80
            for dz,outer in [(-hh/2,True),(hh/2,True),(hh/2,False),(-hh/2,False)]:
                for k in range(N):
                    t=k*tau/N;u=cos(t);v=sin(t)
                    l=1/max(abs(u)/50,abs(v)/rr) if outer else (46.55 if zz<339 else 42.2)
                    vs.append((u*l,v*l,dz))
            ob=mesh('缸孔及水套' if zz<300 else '缸垫结合面',vs,walls(4,N,True),(x,0,zz),mat,.25,Z,True)
    for s in [-1,1]:
        box('缸体端面',(s*207,0,276),(14,192,112),block,3)
        box('缸垫端面',(s*212,0,337),(24,222,21),cast,3)
    for x in bores:
        cyl('火花塞导管',(x,0,405),10,97,titan,Z,1)
        cyl('火花塞陶瓷',(x,0,365),6.5,25,ivory,Z,.7)
        cyl('电极',(x,0,350),2.8,6,chrome,Z,.3)
def cap(a):
    # inverted U-shaped extrusion
    yz=[(-49,441),(-48,477),(-42,501),(-36,509),(36,509),(42,501),(48,477),(49,441),(42,441),(40,474),(35,496),(31,501),(-31,501),(-35,496),(-40,474),(-42,441)]
    # cross section is clockwise
    yz=yz[::-1]
    v=[(x,y,z-475) for x in [-216,216] for y,z in yz]
    mesh('凸轮轴罩',v,walls(2,len(yz))+[tuple(reversed(range(16))),tuple(range(16,32))],(0,67*a,475),red,2.4)
    for ix in [-1,1]:
        box('端面',(ix*212,67*a,475),(10,84,61),red,4)
        cyl('端轴座',(ix*216,67*a,463),23,11,wine,X,1)
bores=[-150,-50,50,150]
# Four shared crankpins, two piston banks, four strokes per cycle
def phase(i):return radians([45,135,-45,225][i])
def firing(bank,i):return radians(([0,270,450,540] if bank<0 else [630,180,360,90])[i])
R=42
L=126
O=V((0,0,174))
root=whole
engine=group('11   曲柄连杆、配气与正时')
G=engine
crank=parent('曲轴  |  720° / 144 帧',O)
turn(crank,1)
root=crank
cyl('曲轴后法兰',(-212,0,0),35,17,titan,X,2)
cyl('曲轴前鼻',(229,0,0),20,65,titan,X,1)
for x in range(-200,201,100):
    cyl('主轴颈',(x,0,0),22,38,chrome,X,1.1)
    for j in [1,-1]:
        ring('止推垫片',(x+14*j,0,0),24,19,3,gold,X,.4)
for i,x in enumerate(bores):
    t=phase(i)
    pin=rx(t)@(Z*R)
    cyl('连杆轴颈',pin+x*X,16,44,chrome,X,.8)
    for d in [-1,1]:
        h=x+d*27
        ob=box('曲柄臂',(h,0,0),(14,43,69),titan,6)
        ob.location=mm(h*X+pin*.38);ob.rotation_euler.x=t
        cyl('曲柄圆肩',h*X+pin,20,14,cast,X,1.4)
        cyl('轴颈油孔',(h+7.25*d)*X+pin,6,1,dark,X,.25)
        arc=[(58*sin(v),-58*cos(v)) for v in [-.94+k*1.88/24 for k in range(25)]]+[(24,-4),(-24,-4)]
        pts=[rx(t)@V((a,y,z)) for a in [-7.7,7.7] for y,z in arc]
        num=len(arc)
        mesh('锻钢平衡块',pts,walls(2,num)+[tuple(reversed(range(num))),tuple(range(num,2*num))],(h,0,0),block,2.4,Z,True)
        for a in [-.48,.48]:
            p=rx(t+a)@V((h+d*7.75,0,-43))
            cyl('平衡钻孔',p,5,.4,dark,X,.1)
# Individual assemblies
pistons=[];rods=[];valves=[];camshafts={}
for side in [-1,1]:
    B=-side*pi/4
    G=group(('A' if side<0 else 'B')+' 列   |   活塞和连杆',engine)
    for i,x0 in enumerate(bores):
        x=x0-side*10
        no=i+1+(side>0)*4
        root=whole
        rail=parent('第 %d 缸  |  轴线'%no,O+x*X,(B,0,0))
        root=rail
        q=phase(i)-B
        ps=parent('活塞 %02d'%no,(0,0,0))
        keys(ps,'location',2,lambda a:(R*cos(a+q)+sqrt(L*L-(R*sin(a+q))**2))*.001)
        pistons.append(ps)
        root=ps
        lat('铝合金活塞裙', (0,0,0),[(41.5,-15),(41.85,-12),(41.85,6),(41.6,9),(41.6,22),(40,24),(35,24),(31,21),(4,21),(4,15),(36,15),(37,-14)],silver,Z,.4,72)
        cyl('活塞顶',(0,0,18),7,6,silver,Z,.5)
        for z,h,m in [(8,3.4,dark),(13.2,2.5,titan),(18,2.1,block)]:
            ring('活塞环',(0,0,z),42,40,h,m,Z,.2,72)
            tor('环口镀层',(0,0,z+.62),41.94,.17,chrome)
        ring('活塞销',(0,0,0),9.3,5.9,84,chrome,X,.5)
        for j in [-1,1]:
            cyl('销孔阴影',(j*42,0,0),6.1,.25,dark,X,.07)
            ring('卡簧',(j*41.6,0,0),11.2,9.4,1.6,titan,X,.2)
            ring('活塞销座',(j*24,0,0),14,9.35,22,cast,X,1)
        root=rail
        arm=parent('连杆 %02d'%no,(0,0,0))
        rods.append(arm)
        keys(arm,'location',1,lambda a:-.001*R*sin(a+q))
        keys(arm,'location',2,lambda a:.001*R*cos(a+q))
        keys(arm,'rotation_euler',0,lambda a:asin(-R*sin(a+q)/L))
        root=arm
        ring('连杆大头',(0,0,0),24,17,16,titan,X,1)
        ring('轴瓦',(0,0,0),17.4,16.05,17.5,gold,X,.35)
        ring('连杆小头',(0,0,L),15,10.3,16,titan,X,1.1)
        ring('铜衬套',(0,0,L),10.5,9.35,16.4,gold,X,.25)
        box('连杆腹板',(0,0,67),(7,17,100),titan,2)
        for j in [-1,1]:
            box('工字梁凸缘',(0,j*9,65),(14,4.3,106),cast,1.8)
            box('大头轴承座',(0,j*22,-1),(15,10,18),titan,2)
            bolt((0,j*22,-10),-Z,4.6,silver)
    G=group(('A' if side<0 else 'B')+' 列   |   双凸轮轴与气门',engine)
    root=whole
    # right-handed local coordinates on both banks
    axis=parent('气门机构坐标系',O,(B,0,0))
    for j in [-1,1]:
        intake=j*side<0
        typ='进气' if intake else '排气'
        root=axis
        cam=parent(typ+'凸轮轴',(0,j*68,319))
        turn(cam,.5)
        camshafts[side,j]=cam
        root=cam
        xend=288 if side<0 else 262
        rod('凸轮芯轴',(-222,0,0),(xend,0,0),12,titan)
        for x in range(-200,201,100):
            cyl('凸轮轴颈',(x-side*10,0,0),15,23,chrome,X,1)
            for d in [-1,1]:ring('止推环',(x-side*10+11*d,0,0),16,11,2.5,gold,X,.35)
        for i,x0 in enumerate(bores):
            x=x0-side*10
            # Flat-tappet envelope from the signed support function
            peak=firing(side,i)+radians(470 if intake else 250)
            W=radians(65);base=22.5;lift=7.5
            lean=-j*atan(51/113)
            start=lean-peak*.5
            curve=[]
            for k in range(120):
                t=-pi+tau*k/120
                f=pi*t/W
                r=base+(lift/2*(1+cos(f)) if abs(t)<W else 0)
                dr=-lift/2*pi/W*sin(f) if abs(t)<W else 0
                a=t+start
                curve.append((r*sin(a)+dr*cos(a),-r*cos(a)+dr*sin(a)))
            root=cam
            for d in [-17,17]:
                pts=[(b,y,z) for b in [-7,7] for y,z in curve]
                mesh(typ+'凸轮',pts,walls(2,120)+[tuple(reversed(range(120))),tuple(range(120,240))],(x+d,0,0),silver,.7,Z,True)
            root=axis
            seat=parent(typ+'座',(x,j*17,206),(lean,0,0))
            root=seat
            pair=parent(typ+'门组 '+str(i+1+4*(side>0)),(0,0,0))
            valves.append(pair)
            def opening(a):
                t=((a-peak)*.5+pi)%tau-pi
                return lift/2*(1+cos(pi*t/W)) if abs(t)<W else 0
            keys(pair,'location',2,lambda a:-.001*opening(a))
            top=math.hypot(113,51)-base
            for d in [-17,17]:
                root=pair
                lat(typ+'门',(d,0,0),[(12.75,0),(13.4,1.4),(12,3.1),(7,5.1),(4,9),(3.1,14),(3.1,top-6)],silver if intake else bronze,Z,.3,36,False)
                cyl('挺柱',(d,0,top-5),14.6,10,titan,Z,.8)
                cyl('挺柱接触面',(d,0,top-.6),14.6,1.2,chrome,Z,.35)
                cyl('弹簧上座',(d,0,top-12),13.8,4,gold,Z,.5)
                root=seat
                ring('气门导管',(d,0,28),6.5,3.3,29,titan,Z,.4,32)
                ring('弹簧下座',(d,0,40),13.8,3.5,4,titan,Z,.55,32)
                height=top-14-42
                sppts=[(d+10.6*cos(k*tau/18),10.6*sin(k*tau/18),42+1.45+(height-2.9)*k/117) for k in range(118)]
                spring=tube('复位弹簧',sppts,1.55,chrome if intake else gold,9,1)
                keys(spring,'scale',2,lambda a:1-opening(a)/(height-2.9))
root=whole
G=main
group('01   缸体、油底壳及飞轮')
loft('油底壳 • 下槽',(-31,0,0),[(0,309,150,27),(9,331,170,27),(60,352,189,23),(82,370,191,19)],dark,3)
loft('油底壳 • 上部',(0,0,0),[(60,408,171,26),(90,441,224,23),(100,449,227,19)],block,3)
for x in range(-163,114,23):
    box('油底壳加强筋',(x,0,35),(6,175,63),titan,2,2.9)
bolt((-89,-88,27),-Y,10,gold)
for z,h,w,d,m in [(98,9,461,241,cast),(104,3,456,237,black),(111,11,463,244,cast)]:
    box('结合面',(0,0,z),(w,d,h),m,1.1,18)
for j in [-1,1]:
    box('曲轴箱侧壁',(0,j*109,164),(446,14,105),block,4)
    box('主油路',(0,j*112,204),(447,16,13),titan,2)
    ring('曲轴油封',(j*215,0,174),62,24,11,block,X,1)
    box('壳体端壁',(j*215,0,236),(12,193,89),block,4)
for a in [-1,1]:
    for x in range(-200,201,50):bolt((x,112*a,94),-Z,5)
    for x in range(-200,201,100):
        box('轴承座加强筋',(x,a*114,157),(17,34,88),block,3)
        bolt((x,a*131,134),a*Y,6)
drive=group('12   飞轮与正时传动')
for x,r,h,m in [(-220,119,20,block),(-235,93,18,titan),(-249,115,17,cast),(-258,122,9,dark),(-266,110,9,silver),(-272,68,9,titan),(-279,33,11,dark)]:
    cyl('飞轮总成',(x,0,174),r,h,m,X,1.4,96)
for k in range(100):
    t=k*tau/100;radial('启动齿圈',polar((-258,0,174),123,t),t,(11,7,4.5),silver,.6)
for k in range(8):bolt(polar((-277,0,174),52,k*pi/4),-X,6)
ring('输出轴',(-288,0,174),25,15,17,silver,X)
for radius in [75,79,103,106]:tor('飞轮车纹',(-270.4,0,174),radius,.6,titan,X,96)
for j in range(12):
    p=polar((-271,0,174),91,tau*j/12)
    cyl('平衡孔倒角',p,7,.9,titan,X,.3)
    cyl('平衡孔',p-X*.5,5.4,.22,dark,X,.05)
for ob in list(drive.objects):move_to(ob,crank)
banks={}
for side in [-1,1]:
    label='A 列  1–4' if side<0 else 'B 列  5–8'
    group(('02' if side<0 else '03')+'   '+label+'  |  缸体、缸盖与点火')
    ang=(pi/4,0,0 if side<0 else pi)
    off=-side*10
    root=parent(label,V((off,0,174))-Euler(ang).to_matrix()@V((0,0,144)),ang)
    banks[side]=root
    cylinders()
    for x in bores:
        cyl('水堵',(x,-103,285),21,5,titan,Y,1)
        tor('封边',(x,-106,285),18,1.7,cast,Y)
    for x in range(-200,201,100):
        box('缸体加强筋',(x,-99,269),(15,29,124),block,3)
        bolt((x,-114,293),-Y,6)
    gallery('凸轮床',451,232,423,12,86,cast)
    gallery('密封垫',451,232,430,4,86,dark,.9)
    gallery('铝合金缸盖',441,216,384,80,83,cast,3)
    for a in [-1,1]:
        for x in bores:
            box('缸盖气道凸台',(x,107*a,385),(85,24,69),cast,8)
        for x in range(-200,201,100):
            cyl('缸盖柱',(x,a*105,385),11,74,cast,Z,1)
        for z in [354,411]:
            box('缸盖横筋',(0,107*a,z),(432,14,5),silver,1.4)
    gallery('罩盖密封边',456,241,438,12,96,wine)
    gallery('气门室盖',442,226,448,21,99,red)
    box('中央盖板',(0,0,449),(432,53,20),red,3)
    for a in [-1,1]:
        cap(a)
        for x in [-198,-101,0,101,198]:
            cyl('紧固耳',(x,115*a,445),9,14,red,Z,1)
            bolt((x,115*a,452),Z,5.6)
        for x in [-188,188]:
            if a<0 and x<0:continue
            cyl('密封胶圈',(x,67*a,509),11,3,black)
            bolt((x,67*a,510.5),Z,6.7)
        for j in [-1,1]:
            for h in [0,1]:
                l=385 if a>0 else 320
                box('抛光凸纹',(0 if a>0 else 30,a*67+j*(23+8*h),510),(l,4,4),silver,1.2,1.95)
    for k in range(4):
        box('脊线',(0,49+k*12,510),(340,4,4),silver,1.1,1.95)
    box('铭牌边框',(28,-67,510),(276,35,4),silver,1.2,6)
    box('铭牌底板',(28,-67,512),(272,31,2),hole,.7,4.5)
    for x in [-99,155]:cyl('铆钉',(x,-67,513.4),2.6,1.1,silver)
    mark('铭文','V8   32V',(24,-67,513.2),32,ivory,space=1.28)
    for j in range(3):
        o=box('饰纹',(115+j*7,-67,514),(4.6,17,1.5),[wine,red,amber][j],.3)
        o.rotation_euler.z=-.28
    cyl('机油口',(-163,-67,511),33,9,wine,Z,2)
    cyl('机油盖',(-163,-67,523),29,17,dark,Z,2)
    for j in range(28):
        a=tau*j/28
        o=box('防滑滚花',(-163+29*cos(a),-67+29*sin(a),523),(3.5,3.5,12),black,1)
        o.rotation_euler.z=a
    tor('机油盖亮边',(-163,-67,532),23,1,gold)
    mark('标记','OIL',(-163,-67,531.9),16,amber)
    box('点火线槽',(0,0,462),(423,42,10),dark,2,14)
    for i,x in enumerate(bores):
        cyl('点火塞套',(x,0,472),18,17,black,Z,2)
        cyl('瓷套',(x,0,485),12,13,titan,Z,2)
        cyl('高压帽',(x,0,494),10,14,dark,Z,2)
        box('点火模块',(x,0,499),(46,29,15),dark,4)
        box('接线端',(x+28,0,498),(15,22,12),titan,2)
        bolt((x-13,0,506),Z,4)
        tube('点火线',[(x+32,0,498),(x+43,0,498),(x+50,8,487),(x+50,10,472)],3.6,black,16)
    rod('点火母线',(-205,10,473),(202,10,473),4,black)
    box('排气法兰',(0,-121,383),(416,11,53),titan,4)
    for x in range(-200,201,100):
        for z in [365,401]:bolt((x,-127,z),-Y,5.1,gold)
    for i,x in enumerate(bores):
        cyl('排气口套管',(x,-136,384),25,21,bronze,Y,1.5)
        tor('根部焊缝',(x,-147,384),21,1.85,gold,Y)
    root=whole
    group(('04' if side<0 else '05')+'   '+label+'  |  排气歧管及集气管')
    for i,b in enumerate(bores):
        x=b+off
        y=[304,352,304,352][i]
        z=[115,115,68,68][i]
        def station(dx,u,h):return (x+dx,side*u,h)
        pts=[station(0,266,247),station(0,293,221),station(-3, y if i%2==0 else 339,190),
             station(-14,y, z+38),station(-41,y,z+8),station(-82,y,z),(-230,side*y,z),(-259,side*y,z)]
        if i==0:pts.pop(5)
        else:pts[5]=station(-105,y,z)
        tube('排气支管 %d'%(i+1+4*(side>0)),pts,21,bronze,40,12)
        vv=path(pts,12)
        for k in [10,30,50]:
            ax=vv[k+1]-vv[k-1]
            tor('热影响区',vv[k],20.7,1.6,heat,ax)
            tor('环形焊道',vv[k],21.35,1.05,silver,ax)
    p=V((-249,side*328,91.5))
    lat('四合一集气管',p,[(54,0),(56,10),(53,24),(37,76),(37,95)],bronze,-X,1,72,False)
    for u,r in [(12,55),(76,37)]:tor('焊道',p-u*X,r,1.5,silver,X)
    ring('排气出口',p-106*X,37,33,40,titan,X)
    ring('V 形抱箍',p-98*X,43,36,13,silver,X,1)
    cyl('管道内壁',p-91*X,33,1,hole,X,.15)
    box('卡箍锁止座',p-98*X+side*41*Y,(14,14,24),cast,2)
    bolt(p-98*X+side*41*Y+12*Z,Z,5)
group('06   八联独立节气门、喷油及燃油导轨')
box('谷底盖板',(0,0,342),(429,121,32),block,8)
for side in [-1,1]:
    off=-side*10
    for i,b in enumerate(bores):
        x=b+off
        axis=V((0,-side,1)).normalized()
        p=V((x,side*86,427))
        cyl('进气法兰',p,37,15,titan,axis,1.6)
        tube('铸铝进气弯管',[(x,side*96,417),(x,side*72,442),(x,side*56,468),(x,side*56,495)],28,cast,40)
        for h,r,l,m in [(475,31,9,titan),(490,30,23,black),(482,31,5,silver),(500,31,5,silver),(515,31,22,cast),(527,32,5,titan)]:
            cyl('节气门体',(x,side*56,h),r,l,m,Z,1)
        base=(x,side*56,453)
        lat('进气喇叭口 %d'%(i+1+4*(side>0)),base,[(28,72),(28,88),(30,101),(34,112),(40,118),(44,119),(46,121),(45,124),(41,125),(35,123),(30,118),(26,108),(23,95),(23,72)],silver,Z,.4,80)
        cyl('进气腔',(x,side*56,528),23.5,2,hole,Z,.2)
        tor('卷边',(x,side*56,575),44,2,chrome)
        rod('喷油嘴',(x,side*75,473),(x,side*101,504),9,dark)
        cyl('油管接头',(x,side*101,500),11,12,blue)
        box('喷油插头',(x+12,side*95,486),(17,16,22),black,2)
        tube('喷油线束',[(x+14,side*102,487),(x+28,side*110,488),(x+33,side*110,510)],3,black,14)
    rod('节气门联动轴',(-192+off,side*56,515),(193+off,side*56,515),6,chrome)
    box('燃油导轨',(off,side*102,513),(384,19,22),gold,3)
    rod('线束',(-187+off,side*114,513),(186+off,side*114,513),4.5,black)
    for j in [-1,1]:
        cyl('AN 接头',(off+195*j,side*102,513),13,21,blue,X,.8,6)
        bolt((off+101*j,side*102,524),Z,4)
        tube('油管',[(off+204*j,side*102,513),(off+221*j,side*100,507),(off+223*j,side*77,468),(off+188*j,side*40,418),(off+172*j,side*26,357)],6,black)
group('07   双列正时系统及凸轮轴齿轮')
def belt(n,x,cs,w,h,m):
    # Outer common tangents, with circular wraps on all pulleys
    angles=[]
    for (a,b,r),(c,d,q) in zip(cs,cs[1:]+cs[:1]):
        angles.append(atan2(d-b,c-a)-acos((r-q)/math.hypot(d-b,c-a)))
    pts=[]
    for i,(a,b,r) in enumerate(cs):
        start=angles[i-1];delta=(angles[i]-start)%tau
        count=int(72*delta/tau)+3
        for k in range(count+1):
            t=start+delta*k/count
            pts.append((a,b,r,t))
    if w>10:
        # registration marks travel on the same arc and straight segments
        spans=[]
        for i,(a,b,r) in enumerate(cs):
            st=angles[i-1];en=angles[i];da=(en-st)%tau
            a2,b2,r2=cs[(i+1)%len(cs)]
            spans.append((da*r,st,a,b,r,True))
            spans.append((sqrt((a2-a)**2+(b2-b)**2-(r2-r)**2),en,a,b,r,False))
        total=sum(e[0] for e in spans)
        dist=4*pi*cs[0][2]
        count=min(range(5,21),key=lambda n:abs(round(dist*n/total)*total/n-dist))
        travel=round(dist*count/total)*total/count
        for i in range(count):
            bar=box('带背标线',(x,0,0),(w*.78,.55,2.9),titan if w>22 else gold,.2)
            prev=0
            for frame in range(145):
                s=(total*i/count+travel*frame/144)%total
                for length,ang0,cy,cz,rad,arc in spans:
                    if s<=length:break
                    s-=length
                t=ang0+s/rad if arc else ang0
                dv=0 if arc else s
                bar.location=mm((x,cy+(rad+h)*cos(t)-dv*sin(t),cz+(rad+h)*sin(t)+dv*cos(t)))
                prev=prev+(t-prev+pi)%tau-pi
                bar.rotation_euler.x=prev
                bar.keyframe_insert(data_path='location',index=1,frame=frame+1)
                bar.keyframe_insert(data_path='location',index=2,frame=frame+1)
                bar.keyframe_insert(data_path='rotation_euler',index=0,frame=frame+1)
    v=[(u,a+(r+dr)*cos(t),b+(r+dr)*sin(t)) for a,b,r,t in pts for u,dr in [(-w/2,0),(w/2,0),(w/2,h),(-w/2,h)]]
    return mesh(n,v,walls(len(pts),4,True),(x,0,0),m,.38,Z,True)
box('前端盖',(221,0,252),(36,188,265),block,15)
for side in [-1,1]:
    ang=-side*pi/4
    p=V((218,side*148,322))
    radial('正时底板',p,ang,(34,199,235),block,14)
    for j in [-1,1]:
        rod('前盖铸造筋',(232,side*(53+43*j),210),(232,side*(226+43*j),383),8,cast)
    for u,v in [(48,230),(59,338),(135,380),(192,293)]:
        bolt((236,side*u,v),X,7)
    dx=288 if side<0 else 262
    cams=[(side*387/2**.5,174+251/2**.5,59),(side*251/2**.5,174+387/2**.5,59)]
    for y,z,r in cams:
        cyl('凸轮轴端盖',(225,y,z),42,37,wine,X,3)
        rear=-221-side*10
        cyl('凸轮后盖',(rear,y,z),33,14,wine,X,2)
        cyl('凸轮后盖密封圈',(rear-8,y,z),27,4,dark,X,1)
        cyl('封盖',(rear-11,y,z),22,5,titan,X,1)
        for j in [-1,1]:bolt((rear-14,y+13*j,z),-X,4)
        rod('凸轮轴承座',(231,y,z),(dx,y,z),32,cast,2)
    holder=G
    G=drive
    timing=[(0,174,29.5)]+(cams if side>0 else cams[::-1])
    belt('正时齿带',dx,timing,22,5,black)
    for y,z,r in timing:
        p=V((dx,y,z))
        index0=len(G.objects)
        if r==59:
            ring('凸轮轴带轮',p,56,44,22,titan,X,1,96)
            ring('阳极氧化外圈',p+12*X,57,44,6,gold,X,1,96)
            tor('切削亮边',p+15*X,53,1,silver,X)
            for k in range(44):
                t=tau*k/44;radial('齿顶',polar(p,57,t),t,(22,4.3,4.6),silver,.6)
            for k in range(7):
                t=tau*k/7+.17
                radial('镂空轮辐',polar(p+8*X,31,t),t,(12,32,11),gold,2)
                bolt(polar(p+15*X,48,t),X,3.3,dark)
            cyl('轮毂',p+X*4,20,26,gold,X,1.8)
            cyl('凸轮锁片',p+X*18,15,4,dark,X,.65)
            bolt(p+X*20,X,10,silver)
        else:
            cyl('惰轮轴',p-23*X,r*.69,48,cast,X,2)
            cyl('同步轮',p,r,24,titan,X,1.5)
            cyl('挡边',p+13*X,r+2,3,silver,X)
            cyl('防尘盖',p+15*X,r-5,3,dark,X)
            bolt(p+17*X,X,8)
        parts=list(G.objects)[index0:]
        rotor=crank
        if r==59:
            rotor=parent('同步带轮轴',p)
            turn(rotor,.5)
        for ob in parts:move_to(ob,rotor)
    G=holder
group('08   附件传动、水泵、发电机和空调压缩机')
aux=[(0,174,73),(190,160,38.42105263),(0,317,52.14285714),(-190,160,52.14285714)]
belt('多楔传动带',347,aux,25,5,black)
for j in range(5):
    belt('皮带纵筋',337+5*j,[(a,b,r+4.9) for a,b,r in aux],2.8,.55,dark)
for y,z,r in aux:
    idx=len(G.objects)
    p=V((347,y,z))
    cyl('传动轴',p-38*X,r*.41,82,titan,X,1.8)
    ring('带轮外环',p,r,r-13,28,dark,X,1.5,80)
    for i in [-1,1]:ring('带轮挡边',p+X*14*i,r+2,r-9,3,titan,X,.7,80)
    tor('机加工亮边',p+X*15, r-3,1,silver,X,80)
    cyl('轴套',p,r*.35,33,dark,X,1.7)
    if r==73:
        for j in range(6):
            t=j*tau/6+.2
            radial('减震轮轮辐',polar(p,45,t),t,(14,45,17),titan,3)
            bolt(polar(p+X*8,37,t),X,4.6)
        ring('减震轮锁环',p+16*X,26,14,6,silver,X)
        bolt(p+18*X,X,12)
    else:
        cyl('轮盘',p,r-7,10,titan,X,2)
        tor('冲压槽',p+X*5,r*.66,2,dark,X)
        for j in range(5):bolt(polar(p+X*5,r*.51,j*tau/5),X,3.7)
        bolt(p+16*X,X,8,gold)
    parts=list(G.objects)[idx:]
    rotor=crank
    if r!=73:
        rotor=parent('附件带轮轴',p)
        turn(rotor,73/r)
    for ob in parts:move_to(ob,rotor)
for u,v in [(0,317),(-190,160),(190,160)]:
    rod('轴毂延长段',(252,u,v),(316,u,v),26,titan)
    for x in [280,300,312]:cyl('轴环',(x,u,v),29,6,silver,X,1)
for x,r,h,m in [(173,59,70,block),(205,65,18,cast),(224,56,32,titan),(246,42,23,cast),(267,32,24,block)]:
    cyl('水泵壳',(x,0,317),r,h,m,X,3)
for j in range(7):
    t=tau*j/7
    bolt(polar((216,0,317),58,t),X,5)
    radial('泵壳肋',polar((224,0,317),48,t),t,(22,22,6),cast,2)
for x,r,h,m in [(135,60,36,dark),(183,62,90,black),(152,70,10,cast),(192,70,19,titan),(233,70,11,cast),(243,61,14,block),(257,41,18,cast)]:
    cyl('发电机外壳',(x,190,160),r,h,m,X,2)
for j in range(16):
    t=tau*j/16
    for x in [171,215]:
        radial('定子铜线',polar((x,190,160),62,t),t,(21,6,15),copper,2.3)
        radial('散热格栅',polar((x,190,160),68,t+.17),t+.17,(35,6,7),cast,1.8)
    radial('发电机端盖扇叶',polar((249,190,160),51,t),t,(15,30,7),cast,1.4)
    if j%4==0:
        rod('发电机拉杆',polar((142,190,160),70,t),polar((241,190,160),70,t),5,cast)
        bolt(polar((241,190,160),70,t),X,5)
for j in range(6):
    t=tau*j/6
    radial('后罩散热孔',polar((116.6,190,160),42,t),t,(2.5,21,9),hole,1)
    if j%2==0:bolt(polar((117,190,160),55,t),-X,4)
cyl('整流器后盖',(114,190,160),26,10,titan,X,2)
cyl('接线端子',(113,195,146),11,17,wine,X,1.5)
cyl('导线压紧螺母',(103,195,146),9,6,gold,X,.5,6)
for z in [105,201]:
    box('发电机支架',(157,136,z),(66,92,17),cast,5)
    bolt((157,153,z+9),Z,7)
for x,r,h,m in [(139,57,40,block),(186,60,89,titan),(152,62,10,silver),(224,65,14,cast),(244,51,32,block)]:
    cyl('空调压缩机',(x,-190,160),r,h,m,X,3)
for j in range(10):
    t=tau*j/10
    radial('压缩机散热筋',polar((188,-190,160),60,t),t,(73,8,6),cast,1.5)
    bolt(polar((232,-190,160),58,t),X,5.4)
for z in [122,192]:
    box('压缩机支架',(166,-141,z),(62,77,17),cast,4)
    bolt((168,-139,z+9),Z,6)
group('09   中央盖板及冷却管路')
box('谷盖前板',(234,0,416),(32,166,108),cast,12)
box('中央铭牌边框',(253,0,420),(10,130,80),silver,4)
box('中央铭牌',(258,0,420),(6,124,74),dark,2.6)
mark('V8 徽标','V8',(262,0,420),65,silver,(pi/2,0,pi/2),1.04)
for a in [-1,1]:
    for b in [-1,1]:bolt((261,51*a,420+26*b),X,3.9,gold)
    rod('冷却管接口',(210,29*a,360),(210,86*a,376),16,cast)
    tube('冷却回流管',[(200,73*a,357),(201,51*a,348),(220,40*a,313),(243,28*a,301)],13,black)
    tube('油压管路',[(135,188*a,150),(85,204*a,140),(38,208*a,112),(-67,194*a,109),(-111,141*a,142)],8,black)
    cyl('金属接头',(125,191*a,149),12,21,gold,X,1,6)
    for u in [-55,37]:cyl('卡套',(u,(199 if u<0 else 208)*a,111),10,8,silver,X,1)
tube('油尺管',[(178,-110,143),(217,-155,98),(235,-230,111),(228,-272,179),(216,-288,254)],5.4,silver)
rod('油尺胶柄',(216,-288,252),(216,-288,278),8,amber)
tor('机油尺拉环',(216,-288,291),15,4.5,amber,(.65,-1,0))
lin()
studio=group('10   摄影棚  |  仅渲染',S.collection)
floor=paint('深灰影棚',(.035,.048,.067),.13,.54)
box('接影地面',(0,0,-12),(60000,60000,23.9),floor,0)
target=mm((5,0,272))
def aim(o,t=target):
    o.rotation_euler=(t-o.location).to_track_quat('-Z','Y').to_euler()
def light(n,p,power,w,h,c):
    d=D.lights.new(n,'AREA');d.energy=power;d.color=c;option(d,'shape','RECTANGLE');d.size=w;d.size_y=h
    o=obj(n,d,p);aim(o)
light('左侧柔光箱',(-540,-710,1120),26,1.1,.55,(1,.91,.81))
light('正面补光',(920,-360,680),18,.56,.82,(.84,.92,1))
light('冷色轮廓',(-320,689,925),24,.85,.39,(.67,.82,1))
light('顶部条灯',(200,190,1390),9,.95,.19,(1,1,1))
light('反光板',(-790,-370,380),10,.18,.73,(.76,.86,1))
cam=obj('主视图',D.cameras.new('产品镜头'),(1580,-1490,1370))
aim(cam);cam.data.lens=70;cam.data.clip_start=.01;S.camera=cam
for o in studio.objects:o.hide_set(True)
world=D.worlds.new('棚拍环境');S.world=world;world.use_nodes=True
bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs[0].default_value=(.31,.36,.45,1);bg.inputs[1].default_value=.36
try:S.render.engine='CYCLES'
except TypeError:pass
S.cycles.samples=48;S.cycles.use_denoising=True;S.cycles.max_bounces=6
S.render.resolution_x=1800;S.render.resolution_y=1500;S.render.resolution_percentage=100
S.render.filepath='//V8.png'
option(S.render.image_settings,'file_format','PNG')
try:S.view_settings.look='AgX - Medium High Contrast'
except:pass
S.view_settings.exposure=-.22
C.view_layer.update()
# Three linked presentations of the same animation
S.name='03  |  完整 V8'
anchor=D.collections.new('00   总成控制')
anchor.objects.link(whole)
main.objects.unlink(whole);main.children.link(anchor)
def scene_variant(n,cols,pos,tgt,lens):
    sc=D.scenes.new(n)
    for col in cols+[studio,anchor]:
        sc.collection.children.link(col)
    sc.world=S.world
    global G
    G=studio
    camera=obj(n,D.cameras.new(n),pos)
    aim(camera,mm(tgt));camera.data.lens=lens;camera.data.clip_start=.01
    sc.camera=camera
    sc.render.engine=S.render.engine
    sc.view_settings.look=S.view_settings.look
    sc.view_settings.exposure=-.04
    sc.render.resolution_x=1800;sc.render.resolution_y=1440
    sc.render.resolution_percentage=100
    sc.cycles.samples=36;sc.cycles.use_denoising=True
    return sc
def col(n):return next(c for c in main.children if c.name.startswith('%02d '%n))
# cut the near-side sleeves and crankcase along the cylinder center plane
G=sect=D.collections.new('13   A 列  |  半剖缸套')
root=whole
root=parent('剖面定位',(10,0,174),(pi/4,0,0))
cut=paint('剖面红',(.56,.032,.009),.37,.32)
for x in bores:
    vs=[];ff=[]
    for i in range(41):
        u=i*pi/40
        for r,h in [(42.2,72),(46.5,72),(46.5,192),(42.2,192)]:
            vs.append((r*cos(u),r*sin(u),h))
    ff=[f[::-1] for f in walls(41,4)]+[(0,3,2,1),(160,161,162,163)]
    ob=mesh('剖开缸套',vs,ff,(x,0,0),titan,.25,Z,True)
    ob.data.materials.append(cut)
    for poly in list(ob.data.polygons)[-2:]:poly.material_index=1
for x in range(-200,201,100):
    box('缸体剖边',(x,22,133),(8,44,124),cast,1.2)
    box('剖切面',(x,-.2,133),(8,.7,124),cut,.25)
box('水套背板',(0,57,134),(409,26,123),block,2)
root=whole
for ob in col(1).objects:
    if '油底壳' in ob.name or ob.location.z<.118:sect.objects.link(ob)
mechanism=scene_variant('01  |  内部联动',[engine,drive],(980,-1630,746),(0,0,273),75)
section=scene_variant('02  |  A 列剖视',[engine,drive,sect]+[col(i) for i in [3,5,6,7,8,9]],(785,-1900,850),(0,0,267),72)
core=D.collections.new('14   曲轴与连杆特写')
for ob in [*engine.objects,*drive.objects]:
    if ob==crank or ob.parent==crank and ob.location.x<.245:
        core.objects.link(ob)
for sub in engine.children:
    if '活塞和连杆' in sub.name:core.children.link(sub)
detail=scene_variant('04  |  八缸活塞特写',[core],(1250,-1030,746),(-12,0,202),82)
for sc in [S,mechanism,section,detail]:
    sc.frame_start=1;sc.frame_end=144;sc.render.fps=24
    sc.render.filepath='//V8_'+sc.name[:2]+'_'
    for i,no in enumerate([1,8,6,2,7,3,4,5]):
        sc.timeline_markers.new('%d 缸做功'%no,frame=1+i*18)
    sc.frame_set(1)
    for ob in studio.objects:ob.hide_set(True,view_layer=sc.view_layers[0])
    sc['说明']='空格播放 • 144 帧为四冲程循环 • 每 18 帧一个做功上止点 • 采用演示慢速'
    sc['本模型缸号']='A 列 1–4、B 列 5–8，均从飞轮端至带轮端。'
    sc['曲柄连杆']='缸心距 100 mm，缸径 84.4 mm，行程 84 mm，连杆中心距 126 mm。'
    sc['用途']='运动演示。外壳、油道、配气结构和配合间隙作了简化。'
readme=D.texts.new('使用说明  ·  V8')
readme.write('V8  /  双顶置凸轮轴 32 气门\n\n空格播放或暂停，拖动时间轴检查任意位置。\n顶部场景下拉框可切换内部联动、A 列剖视和完整 V8。\n同一套物件由三个场景共用。时间轴按场景独立。\n\n第 1–144 帧循环，24 fps。曲轴转两圈，每个凸轮轴转一圈。\n第 145 帧作为下一轮首帧，不参与播放。\n回放速度为演示慢速。所有运动烘焙为原生关键帧，无须启用脚本。\n\nA 列 1–4、B 列 5–8，均从飞轮端向前编号。\n示意做功次序为 1 / 8 / 6 / 2 / 7 / 3 / 4 / 5。\n模型用于外观展示和运动观察，省略了油路、气道与轴承座的内部细节。')
readme.write('\n第四场景单独展示曲轴、飞轮和八套活塞连杆，可用于观察两列连杆共用曲柄销的运动。\n')
C.window.scene=mechanism
target=mm((0,0,273))
cam=mechanism.camera
for area in C.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active
        sp.clip_start=.001;sp.clip_end=100
        rv=sp.region_3d
        rv.view_location=target;rv.view_distance=1.20;rv.view_rotation=cam.rotation_euler.to_quaternion()
        sp.overlay.show_overlays=True;sp.overlay.show_extras=False;sp.overlay.show_text=False
        sp.overlay.show_floor=False;sp.overlay.show_axis_x=False;sp.overlay.show_axis_y=False;sp.overlay.show_cursor=False
        sp.overlay.show_relationship_lines=False
        sh=sp.shading
        option(sh,'type','SOLID');option(sh,'color_type','MATERIAL')
        sh.studio_light='studio.sl';sh.show_cavity=True;option(sh,'cavity_type','BOTH')
        sh.curvature_ridge_factor=1.12;sh.curvature_valley_factor=1.1
        sh.show_specular_highlight=True
        option(sh,'background_type','VIEWPORT');sh.background_color=(.045,.052,.067)
print('Built',len(main.all_objects),'objects')
C.view_layer.update()
args=sys.argv[sys.argv.index('--')+1:]
print('Scenes',[(s.name,len(s.objects)) for s in D.scenes])
if 'check' in args:
    e=0;ext=[[],[],[],[],[],[],[],[]];gaps=[]
    for f in range(1,146):
        mechanism.frame_set(f)
        for ix,(ps,arm) in enumerate(zip(pistons,rods)):
            ex=arm.matrix_world@mm((0,0,L))
            e=max(e,(ex-ps.matrix_world.translation).length)
            cpin=crank.matrix_world@mm(V((bores[ix%4]+(10 if ix<4 else -10),0,0))+rx(phase(ix%4))@(Z*R))
            e=max(e,(cpin-arm.matrix_world.translation).length)
            ext[ix].append(1000*ps.location.z)
            gaps.append(206-2.1+min(1000*valves[ix//4*8+ix%4+t].location.z for t in [0,4])-24-ps.location.z*1000)
        if f in [1,145]:
            print('ANGLE',f,crank.rotation_euler.x,camshafts[-1,1].rotation_euler.x)
    print('CHECK',1000*e,min(gaps),[round(max(a)-min(a),4) for a in ext])
    assert e<.000001 and min(gaps)>0 and all(abs(max(a)-min(a)-84)<.001 for a in ext)
    mechanism.frame_set(1)
if 'save' in args:
    print(bpy.ops.wm.save_as_mainfile(filepath=str(folder/'V8_内部联动.blend'),compress=True))
if 'test' in args or 'video' in args or 'stills' in args:
    prefs=C.preferences.addons['cycles'].preferences
    devices=prefs.get_devices_for_type('OPTIX')
    if any(d.type=='OPTIX' for d in devices):
        prefs.compute_device_type='OPTIX'
        for d in devices:d.use=d.type=='OPTIX'
    if 'stills' in args:
        for i,sc in enumerate([mechanism,section,detail]):
            C.window.scene=sc
            sc.cycles.device='GPU';sc.cycles.samples=18
            sc.render.resolution_percentage=80
            sc.frame_set([9,13,7][i])
            sc.render.filepath=str(folder/['V8_internal.png','V8_section.png','V8_crank.png'][i])
            bpy.ops.render.render(write_still=True,scene=sc.name)
    if 'video' in args:
        sc=mechanism
        sc.cycles.device='GPU';sc.cycles.samples=6;sc.cycles.max_bounces=4
        sc.render.use_persistent_data=True
        sc.render.resolution_x=1152;sc.render.resolution_y=864
        sc.render.filepath=str(folder/'V8_motion.mp4')
        sc.render.use_file_extension=False
        option(sc.render.image_settings,'media_type','VIDEO')
        option(sc.render.image_settings,'file_format','FFMPEG')
        option(sc.render.ffmpeg,'format','MPEG4')
        option(sc.render.ffmpeg,'codec','H264')
        option(sc.render.ffmpeg,'constant_rate_factor','HIGH')
        bpy.ops.render.render(animation=True,scene=sc.name)
    for i,sc in enumerate([mechanism,section,S] if 'test' in args else []):
        C.window.scene=sc
        sc.cycles.device='GPU';sc.cycles.samples=6
        sc.frame_set([8,24,11][i])
        sc.render.resolution_percentage=46
        sc.render.filepath=str(folder/('motion%d.png'%i))
        bpy.ops.render.render(write_still=True,scene=sc.name)
