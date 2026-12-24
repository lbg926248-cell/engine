using UnityEngine;
using UnityEngine.UI;
using System;
using System.Collections.Generic;
using System.IO;
using static V8Plot;

public class V8Lab:MonoBehaviour {
    public Camera eye;
    public Transform pose;
    readonly V8State state=new V8State();
    V8Part[] parts;
    const float Width=1600,Height=900;
    RectTransform front,back;
    Font font;
    float yaw=43,pitch=23,zoom=.96f;
    int mode=0,system=0,selection=0;
    int lastWidth,lastHeight;
    readonly string[] systems={"全部系统","缸体与外壳","曲柄连杆","配气机构","正时传动","进排气","燃油供给","润滑系统","冷却系统","点火系统","电气附件","紧固件"};
    static Color C(string code){Color c;ColorUtility.TryParseHtmlString("#"+code,out c);return c;}
    readonly Color ink=C("101A25"),panel=C("101D29"),muted=C("8DA6B9"),solid=C("1B3140"),edge=C("284151"),white=C("EAF6FF"),aqua=C("51E6CA"),orange=C("FF996B"),cyan=C("6DACFF");
    class Key{
        public Rect rect;public Image bg; public Text text;public Action click; public Func<bool> on;public bool danger;
    }
    readonly List<Key> keys=new List<Key>();
    Text rpm,temp,oil,health,angle,inlet,outlet,status,dtc,desc,readout,rate,source,title,runName,freezeName,selectedInfo;
    readonly Text[] stroke=new Text[8],numbers=new Text[8];
    readonly Image[] wells=new Image[8],accents=new Image[8];
    Image healthbar,indicator;
    V8Plot plot;
    readonly float[] samples=new float[121];
    float lastSample,nextRefresh;
    Vector2 last;
    bool dragging;
    Text locate;
    bool test;
    string testDir;

    RectTransform RectAt(Transform parent,string label,float x,float y,float w,float h){
        var r=new GameObject(label,typeof(RectTransform)).GetComponent<RectTransform>();
        r.SetParent(parent,false);r.pivot=r.anchorMin=r.anchorMax=new Vector2(0,1);
        r.anchoredPosition=new Vector2(x,-y);r.sizeDelta=new Vector2(w,h);return r;
    }
    RectTransform Plane(string label,float z){
        var r=new GameObject(label,typeof(RectTransform),typeof(Canvas)).GetComponent<RectTransform>();
        r.SetParent(transform,false);r.sizeDelta=new Vector2(Width,Height);
        var canvas=r.GetComponent<Canvas>();canvas.renderMode=RenderMode.WorldSpace;canvas.worldCamera=eye;
        canvas.sortingOrder=z<0?2:0;
        r.position=new Vector3(0,1.4f,z);r.localScale=Vector3.one*(2*Mathf.Tan(14*Mathf.Deg2Rad)*(2.6f+z)/900f);
        return r;
    }
    Image Box(float x,float y,float w,float h,Color col,RectTransform layer=null){
        var im=RectAt(layer?layer:front,"Surface",x,y,w,h).gameObject.AddComponent<Image>();
        im.raycastTarget=false;im.color=col;return im;
    }
    Text T(float x,float y,float w,float h,string str,int size,Color col,bool bold=false,TextAnchor align=TextAnchor.MiddleLeft){
        var t=RectAt(front,str==""?"Signal":str,x,y,w,h).gameObject.AddComponent<Text>();
        t.font=font;t.fontSize=size;t.text=str;t.color=col;t.alignment=align;
        t.horizontalOverflow=HorizontalWrapMode.Overflow;t.verticalOverflow=VerticalWrapMode.Overflow;
        t.fontStyle=bold?FontStyle.Bold:FontStyle.Normal;t.raycastTarget=false;t.supportRichText=false;
        return t;
    }
    Text Center(float x,float y,float w,float h,string s,int pt,Color col,bool b=false){return T(x,y,w,h,s,pt,col,b,TextAnchor.MiddleCenter);}
    Text Btn(float x,float y,float w,float h,string str,Action action,Func<bool> on=null,bool danger=false){
        var k=new Key{rect=new Rect(x,y,w,h),bg=Box(x,y,w,h,solid),text=Center(x,y,w,h,str,17,white,true),click=action,on=on,danger=danger};
        keys.Add(k);return k.text;
    }
    V8Plot Plot(RectTransform r,Action<VertexHelper> draw){
        var a=RectAt(r,"Telemetry",0,0,1600,900).gameObject.AddComponent<V8Plot>();a.draw=draw;a.raycastTarget=false;return a;
    }
    void Background(VertexHelper v){
        var line=C("182E3C");
        for(int k=0;k<4;k++)Arc(v,510,428,165+45*k,0,Mathf.PI*2,1.2f,line);
        for(int i=0;i<120;i++){
            float t=i*Mathf.PI/60,x=Mathf.Cos(t),y=Mathf.Sin(t);
            float r=i%5==0?322:315;
            Line(v,510+310*x,428+310*y,510+r*x,428+r*y,1.6f,i%5==0?edge:line);
        }
        for(int i=0;i<14;i++)for(int j=0;j<9;j++){
            float x=54+i*70,y=175+j*65;
            if(Vector2.Distance(new Vector2(x,y),new Vector2(510,428))>337)
                Line(v,x,y,x+2,y,2,edge);
        }
    }
    void Draw(VertexHelper v){
        for(int i=0;i<4;i++)Line(v,1260,177+i*18,1536,177+i*18,1,edge);
        for(int i=0;i<120;i++){
            float x=1260+2.3f*i;
            Line(v,x,229-samples[i],x+2.3f,229-samples[i+1],2.7f,aqua);
        }
        for(int i=0;i<48;i++){
            float x=1045+i*10.23f;
            Line(v,x,551,x,551+(i%6==0?14:8),4f,i*15<=state.signal.angle720?aqua:edge);
        }
    }
    void Layout(){
        Box(0,0,1600,900,C("09131E"),back);
        Plot(back,Background);
        Box(40,81,1520,1.4f,edge);
        for(int i=0;i<3;i++)Box(42+10*i,28,6,29,aqua).rectTransform.localRotation=Quaternion.Euler(0,0,-18);
        T(91,17,100,50,"V8",34,white,true);
        Box(159,28,2,30,edge);
        T(183,18,310,46,"发动机检修实验台",25,white,true);
        T(464,21,340,46,"POWERTRAIN   /   V8 LAB",15,muted,true);
        indicator=Box(1082,38,8,8,aqua);
        source=T(1103,22,240,40,"仿真数据",17,aqua,true);
        Btn(1360,21,96,42,"仿真",()=>{if(state.live)state.ToggleFeed();},()=>!state.live);
        Btn(1462,21,98,42,"本地流",()=>{if(!state.live)state.ToggleFeed();},()=>state.live);

        for(int i=0;i<3;i++){
            int m=i;Btn(40+111*i,103,105,45,new[]{"整机","去外壳","曲柄连杆"}[i],()=>SetView(m),()=>mode==m&&system==0);
        }
        Btn(387,103,49,45,"<",()=>SetSystem(-1));
        title=Center(439,103,164,45,"全部系统",18,white,true);
        Btn(607,103,49,45,">",()=>SetSystem(1));
        Btn(852,103,118,45,"复位视角",ResetView);
        T(41,157,400,29,"拖动旋转    /    滚轮缩放    /    H 切换外壳",15,muted);
        selectedInfo=T(41,685,890,32,"",17,white,true);
        Box(40,725,930,1,edge);
        T(40,736,145,44,"演示工况",18,muted,true);
        string[] faults={"正常运行","单缸失火","冷却异常","油压偏低"};
        for(int i=0;i<4;i++){
            int f=i;Btn(178+i*200,736,192,46,faults[i],()=>state.Scenario(f),()=>state.signal.fault==f,f>0);
        }
        Box(1016,103,544,679,panel);
        Box(1016,103,4,35,aqua);
        T(1044,112,300,38,"实时监测",21,white,true);
        status=T(1300,112,234,38,"",17,aqua,true,TextAnchor.MiddleRight);
        rpm=T(1042,152,204,72,"900",53,white,true);
        T(1045,218,202,25,"发动机转速  /  RPM",15,muted);
        T(1260,145,274,26,"转速趋势    ·    12 s",14,muted,false,TextAnchor.MiddleRight);
        Box(1044,255,489,1,edge);
        string[] metrics={"冷却液温度  °C","机油压力  kPa","健康评分  /  100"};
        for(int i=0;i<3;i++)T(1044+168*i,262,167,30,metrics[i],16,muted);
        temp=T(1044,291,148,45,"",31,white,true);
        oil=T(1212,291,148,45,"",31,white,true);
        health=T(1380,291,148,45,"",31,aqua,true);
        Box(1456,311,75,7,solid);healthbar=Box(1456,311,75,7,aqua);
        Box(1044,348,489,1,edge);
        T(1044,357,210,37,"气缸状态",19,white,true);
        T(1263,357,270,37,"点击缸号定位   /   A · B 列",15,muted,false,TextAnchor.MiddleRight);
        for(int i=0;i<8;i++){
            int k=i;int row=i/4;
            float x=1075+(i%4)*116,y=400+row*51;
            if(i%4==0)T(1044,y,28,43,row==0?"A":"B",17,muted,true);
            wells[i]=Box(x,y,110,43,solid);
            numbers[i]=T(x+10,y,32,43,(i+1).ToString("D2"),17,white,true);
            stroke[i]=T(x+48,y,58,43,"",16,white);
            accents[i]=Box(x,y+40,110,3,aqua);
            keys.Add(new Key{rect=new Rect(x,y,110,43),click=()=>SelectCylinder(k+1)});
        }
        angle=T(1044,506,317,38,"",18,white,true);
        readout=T(1274,506,258,38,"",16,aqua,false,TextAnchor.MiddleRight);
        inlet=T(1044,574,244,35,"",17,white);
        outlet=T(1289,574,246,35,"",17,white);
        Box(1044,620,489,1,edge);
        T(1044,629,460,35,"诊断信息   /   DTC",16,muted,true);
        dtc=T(1044,663,482,45,"",25,aqua,true);
        desc=T(1044,714,487,44,"",16,muted);
        locate=Btn(1407,662,125,45,"定位系统",Locate);
        plot=Plot(front,Draw);
        Box(40,802,1520,1.3f,edge);
        runName=Btn(40,824,131,52,"停机",ToggleRun,()=>!state.running);
        freezeName=Btn(180,824,131,52,"暂停",TogglePause,()=>state.paused);
        Btn(320,824,121,52,"步进 5°",Step);
        T(476,824,90,52,"目标转速",17,muted);
        int[] targets={900,1800,3000};
        for(int i=0;i<3;i++){
            int val=targets[i];Btn(570+i*112,824,105,52,val.ToString(),()=>SetSpeed(val),()=>!state.live&&state.rpmTarget==val);
        }
        rate=T(925,824,314,52,"",16,muted);
        Btn(1239,824,151,52,"清除故障",()=>state.Scenario(0));
        Btn(1399,824,161,52,"重置实验",ResetAll);
    }
    void Start(){
        QualitySettings.vSyncCount=0;QualitySettings.antiAliasing=4;Application.targetFrameRate=60;
        font=Font.CreateDynamicFontFromOSFont(new[]{"Microsoft YaHei","Microsoft YaHei UI","SimHei","Noto Sans CJK SC","Droid Sans Fallback","Arial"},32);
        if(!font)font=Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
        back=Plane("参考平面",1.2f);front=Plane("世界空间仪表",-0.88f);
        parts=pose.GetComponentsInChildren<V8Part>(true);
        Layout();ResetAll();Resize();Refresh();
        var args=Environment.GetCommandLineArgs();int j=Array.IndexOf(args,"-v8proof");
        if(j>=0&&j+1<args.Length){test=true;testDir=args[j+1];StartCoroutine(Proof());}
    }
    void Resize(){
        lastWidth=Screen.width;lastHeight=Screen.height;
        float scale=Mathf.Max(1,Width/Height/eye.aspect);
        eye.fieldOfView=Mathf.Atan(Mathf.Tan(14*Mathf.Deg2Rad)*scale)*Mathf.Rad2Deg*2;
    }
    void ResetView(){pitch=23;yaw=43;zoom=.96f;}
    void ResetAll(){
        if(state.live)state.ToggleFeed();
        state.running=true;state.paused=false;state.selected=1;state.rpmTarget=900;
        state.signal=new V8Signal();selection=0;SetView(0);ResetView();
        for(int i=0;i<121;i++)samples[i]=15;
    }
    void SetView(int m){mode=m;system=0;selection=0;RefreshVisibility();}
    void SetSystem(int d){system=(system+d+systems.Length)%systems.Length;selection=0;mode=0;RefreshVisibility();}
    void SelectCylinder(int c){
        state.selected=c;selection=c;mode=1;system=0;
        yaw=c<5?22:158;pitch=9;zoom=1.02f;RefreshVisibility();
    }
    void Locate(){
        var s=state.signal;
        if(s.fault==0){SelectCylinder(state.selected);return;}
        system=s.fault==1?9:s.fault==2?8:7;
        selection=0;mode=0;yaw=s.fault==1&&s.badCylinder>4?154:26;
        pitch=18;zoom=1.03f;RefreshVisibility();
    }
    void ToggleRun(){if(state.live)return;state.running=!state.running;state.paused=false;}
    void TogglePause(){if(!state.live)state.paused=!state.paused;}
    void Step(){if(state.live)return;state.paused=true;state.signal.angle720=Mathf.Repeat(state.signal.angle720+5,720);}
    void SetSpeed(int n){if(state.live)return;state.rpmTarget=n;state.running=true;state.paused=false;}
    void RefreshVisibility(){
        foreach(var p in parts){
            bool show=system>0?p.systemId==system:mode==0||mode==1&&!p.shell||mode==2&&p.systemId==2;
            p.gameObject.SetActive(show);
        }
    }
    void Refresh(){
        var s=state.signal;
        bool off=s.rpm<1,err=s.fault!=0;
        source.text=state.live?state.feedMessage:"本机仿真数据";
        source.color=indicator.color=state.live&&state.feedMessage!="本地数据流"?orange:aqua;
        status.text=state.live?"外部输入":state.paused?"已暂停":off?"已停机":"运转中";
        runName.text=state.running?"停机":"启动";freezeName.text=state.paused?"继续":"暂停";
        rate.text=state.live?"转角由数据流驱动":"动画慢放  1/60     ·     空格暂停";
        rpm.text=Mathf.RoundToInt(s.rpm).ToString();temp.text=s.coolantC.ToString("F1");oil.text=s.oilKPa.ToString("F0");
        temp.color=s.fault==2?orange:white;oil.color=s.fault==3?orange:white;
        health.text=state.Health.ToString();health.color=healthbar.color=err?orange:aqua;
        healthbar.rectTransform.sizeDelta=new Vector2(75*state.Health/100f,7);
        for(int i=0;i<8;i++){
            int c=i+1;bool bad=s.fault==1&&s.badCylinder==c;
            bool hot=c==state.Active&&!off;
            wells[i].color=bad?C("542E2C"):hot?C("154D4C"):solid;
            numbers[i].color=stroke[i].color=bad?orange:hot?aqua:white;
            stroke[i].text=off?"停止":state.Stroke(c);
            accents[i].color=c==state.selected?cyan:wells[i].color;
        }
        angle.text="曲轴  "+s.angle720.ToString("F0")+"° / 720°";
        readout.text=off?"无做功":s.fault==1&&state.Active==s.badCylinder?"失火  ·  "+state.Active+" 缸":"做功起始缸  "+state.Active;
        inlet.text=state.selected+" 缸进气升程  "+state.Lift(true).ToString("F1")+" mm";
        outlet.text="排气升程  "+state.Lift(false).ToString("F1")+" mm";
        dtc.color=err?orange:aqua;
        locate.text=err?"定位系统":"定位气缸";
        dtc.text=state.Code+"    "+new[]{"未检测到故障",s.badCylinder+" 缸失火","冷却液温度异常","机油压力偏低"}[s.fault];
        desc.text=new[]{"选择缸号后，可向该缸注入模拟失火故障。","定位到 "+s.badCylinder+" 缸。请在点火系统中观察对应模块。","切换到冷却系统，观察水泵与冷却管路。","切换到润滑系统，观察油底壳和润滑管路。"}[s.fault];
        if(state.live){
            status.text=state.feedMessage=="本地数据流"?"接收中":"未更新";
            if(!state.HasLiveSample){
                rpm.text=temp.text=oil.text=health.text="--";
                dtc.text="等待外部数据";dtc.color=muted;
                readout.text="";angle.text="曲轴角度  --";
                inlet.text=outlet.text="";healthbar.rectTransform.sizeDelta=Vector2.zero;
                for(int i=0;i<8;i++){stroke[i].text="--";wells[i].color=solid;}
            }
            desc.text="由本地文件驱动，切回仿真可调速和注入故障。";
        }
        title.text=systems[system];
        selectedInfo.text=system>0?"分系统观察    /    "+systems[system]:selection>0?(selection<5?"A":"B")+" 列    /    "+selection+" 缸    ·    "+state.Stroke(selection):"做功顺序    1   8   6   2   7   3   4   5";
        foreach(var p in parts){
            bool fault=s.fault==1&&p.cylinder==s.badCylinder || s.fault==2&&p.systemId==8 ||s.fault==3&&p.systemId==7;
            p.Tint(fault?-.86f:selection>0&&p.cylinder==selection?.72f:0);
        }
        plot.SetVerticesDirty();
    }
    void Update(){
        if(lastWidth!=Screen.width||lastHeight!=Screen.height)Resize();
        Vector2 mouse;
        RectTransformUtility.ScreenPointToLocalPointInRectangle(front,Input.mousePosition,eye,out mouse);
        mouse=new Vector2(mouse.x+800,450-mouse.y);
        bool click=Input.GetMouseButtonDown(0),hit=false;
        foreach(var b in keys){
            bool hover=b.rect.Contains(mouse);
            bool locked=state.live&&(b.rect.y==736||b.rect.y==824&&b.rect.x<1399);
            if(hover&&click&&!locked){b.click();hit=true;nextRefresh=0;}
            if(!b.bg)continue;
            if(locked){b.bg.color=ink;b.text.color=muted;continue;}
            bool on=b.on!=null&&b.on();
            b.bg.color=on?(b.danger?orange:aqua):hover?edge:solid;
            b.text.color=on?ink:hover?aqua:white;
        }
        var area=new Rect(36,152,949,558);
        if(click&&!hit&&area.Contains(mouse)){dragging=true;last=mouse;}
        if(Input.GetMouseButtonUp(0))dragging=false;
        if(dragging){
            yaw-=(mouse.x-last.x)*.36f;pitch=Mathf.Clamp(pitch-(mouse.y-last.y)*.31f,-75,82);last=mouse;
        }
        if(area.Contains(mouse))zoom=Mathf.Clamp(zoom+Input.mouseScrollDelta.y*.07f,.64f,1.54f);
        if(Input.GetKeyDown(KeyCode.Space))TogglePause();
        if(Input.GetKeyDown(KeyCode.H))SetView((mode+1)%3);
        if(Input.GetKeyDown(KeyCode.R))ResetAll();
        if(Input.GetKeyDown(KeyCode.RightArrow))Step();
        if(Input.GetKeyDown(KeyCode.Escape)&&!Application.isEditor)Application.Quit();
        for(int i=1;i<=8;i++)if(Input.GetKeyDown((KeyCode)((int)KeyCode.Alpha0+i)))SelectCylinder(i);
        if(!test)state.Tick(Mathf.Min(Time.unscaledDeltaTime,.1f));
        if((!state.paused||state.live)&&Time.unscaledTime-lastSample>=.10f){
            lastSample=Time.unscaledTime;
            Array.Copy(samples,1,samples,0,120);samples[120]=Mathf.Min(56,state.signal.rpm/60);
        }
        bool crank=mode==2||system==2;
        pose.GetChild(0).localPosition=Vector3.down*(crank ? .197f : .271f);
        pose.localPosition=new Vector3(-.416f,1.426f,0);
        pose.localRotation=Quaternion.Euler(0,-9.1f,0)*Quaternion.Euler(-pitch,0,0)*Quaternion.Euler(0,yaw,0);
        pose.localScale=Vector3.one*(crank?1.56f:1f)*zoom;
        Shader.SetGlobalFloat("_V8Crop",1);
        foreach(var p in parts)if(p.gameObject.activeSelf)p.Apply(state.signal.angle720);
        if(Time.unscaledTime>=nextRefresh){Refresh();nextRefresh=Time.unscaledTime+.04f;}
    }
    System.Collections.IEnumerator Proof(){
        for(int i=0;i<5;i++){
            if(i==4){ResetAll();state.Scenario(3);state.Tick(2f);Locate();}
            if(i==1){SelectCylinder(6);state.Scenario(1);state.signal.angle720=205;state.Tick(.5f);}
            if(i==2){ResetAll();SetView(2);state.signal.angle720=44;SetSpeed(3000);state.Tick(.45f);}
            if(i==3){ResetAll();SetView(1);state.signal.angle720=45;state.Scenario(2);state.Tick(6);}
            Refresh();
            for(int f=0;f<4;f++)yield return null;
            var rt=RenderTexture.GetTemporary(1600,900,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Default,4);
            eye.targetTexture=rt;eye.Render();RenderTexture.active=rt;
            var image=new Texture2D(1600,900,TextureFormat.RGB24,false);
            image.ReadPixels(new Rect(0,0,1600,900),0,0);image.Apply();
            File.WriteAllBytes(Path.Combine(testDir,"lab"+i+".png"),image.EncodeToPNG());
            RenderTexture.active=null;eye.targetTexture=null;RenderTexture.ReleaseTemporary(rt);Destroy(image);
        }
        bool ok=true;
        for(int i=1;i<=11;i++){
            system=i;RefreshVisibility();
            if(!Array.Exists(parts,p=>p.gameObject.activeSelf&&p.systemId==system))ok=false;
            if(Array.Exists(parts,p=>p.gameObject.activeSelf&&p.systemId!=system))ok=false;
        }
        for(int i=1;i<=8;i++){
            SelectCylinder(i);state.Scenario(1);
            if(state.Code!="P030"+i||!Array.Exists(parts,p=>p.systemId==2&&p.cylinder==i&&p.gameObject.activeSelf))ok=false;
            Locate();
            if(!Array.Exists(parts,p=>p.systemId==9&&p.cylinder==i&&p.gameObject.activeSelf))ok=false;
        }
        ResetAll();Step();state.Tick(.05f);
        ok &= state.paused&&state.signal.angle720==5f;
        var file=Path.Combine(testDir,"feed-test.json");
        state.feedPath=file;
        File.WriteAllText(file,JsonUtility.ToJson(new V8Signal{rpm=1650,coolantC=94,oilKPa=278,angle720=310,fault=1,badCylinder=5}));
        state.ToggleFeed();state.Tick(.01f);
        ok &= state.signal.rpm==1650 && state.signal.angle720==310 && state.Code=="P0305";
        yield return new WaitForSecondsRealtime(1.65f);
        state.Tick(.01f);
        ok &= state.feedMessage.StartsWith("数据中断") && state.signal.angle720==310;
        Debug.Log((ok?"V8 PLAYER OK ":"V8 PLAYER FAIL ")+parts.Length+" | systems, cylinders, step, feed and timeout");
        Application.Quit(ok?0:1);
    }
}
