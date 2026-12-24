using System;
using UnityEngine;
using System.IO;

// Standalone classroom simulation. Values are illustrative, not service limits.
[Serializable]
public class V8Signal {
    public float rpm=900, coolantC=88, oilKPa=223, angle720;
    public int fault; // 0 none, 1 misfire, 2 cooling, 3 lubrication
    public int badCylinder=3;
    public bool Valid(){
        return rpm>=0&&rpm<=10000 && coolantC>=-60&&coolantC<=180 && oilKPa>=0&&oilKPa<=1500 &&
            angle720>=0&&angle720<720 && fault>=0&&fault<=3&&badCylinder>=1&&badCylinder<=8;
    }
}
public class V8State {
    public readonly int[] fire={1,8,6,2,7,3,4,5};
    public V8Signal signal=new V8Signal();
    public bool running=true, paused=false, live=false;
    public int selected=1, rpmTarget=900;
    public float speed=1f/60f;
    public string feedMessage="";
    float clock, nextRead, lastChange=-100;
    long stamp;
    public string Code {get{
        var d=signal;
        return d.fault==1?"P030"+d.badCylinder:d.fault==2?"P0217":d.fault==3?"P0524":"OK";
    }}
    public int Health {get{return signal.fault==0?100:signal.fault==1?72:signal.fault==2?56:38;}}
    public float Phase(int cylinder){return Mathf.Repeat(signal.angle720-90*Array.IndexOf(fire,cylinder),720);}
    public int Active {get{return fire[Mathf.Clamp((int)(signal.angle720/90),0,7)];}}
    public string Stroke(int c){
        float a=Phase(c);
        if(signal.fault==1&&c==signal.badCylinder)return "失火";
        return a<180?"做功":a<360?"排气":a<540?"进气":"压缩";
    }
    public float Lift(bool intake){
        float d=Mathf.Abs(Mathf.Repeat(Phase(selected)-(intake?470:250)+360,720)-360);
        return d>=130?0:3.75f*(1+Mathf.Cos(d*Mathf.PI/130));
    }
    public void Scenario(int f){
        if(live)return;
        signal.fault=f;
        if(f==1)signal.badCylinder=selected;
    }
    public void Tick(float dt){
        if(live){ReadFeed();return;}
        if(paused)return;
        var s=signal;
        clock+=dt;
        float rpm=running?rpmTarget+Mathf.Sin(clock*1.9f)*7:0;
        if(running&&s.fault==1)rpm+=Mathf.Sin(clock*12)*54-77;
        s.rpm=Mathf.MoveTowards(s.rpm,rpm,dt*2400);
        s.coolantC=Mathf.MoveTowards(s.coolantC,!running?28:s.fault==2?116:86+rpmTarget*.002f,dt*(running?6f:.4f));
        s.oilKPa=Mathf.MoveTowards(s.oilKPa,Mathf.Clamp01(s.rpm/500)*(s.fault==3?48:159+s.rpm*.071f+Mathf.Sin(clock*3)*3),dt*270);
        s.angle720=Mathf.Repeat(s.angle720+6*s.rpm*dt*speed,720);
    }
    public static string FeedFile {get{return Path.Combine(Path.GetDirectoryName(Application.dataPath),"V8_feed.json");}}
    public string feedPath;
    public bool HasLiveSample { get { return stamp!=0; } }
    public void ToggleFeed(){
        live=!live;stamp=0;nextRead=0;lastChange=-100;feedMessage="";
        if(!live){signal=new V8Signal();paused=false;running=true;rpmTarget=900;}
    }
    void ReadFeed(){
        if(Time.unscaledTime<nextRead)return;
        nextRead=Time.unscaledTime+.05f;
        try{
            var file=new FileInfo(feedPath??FeedFile);
            if(!file.Exists){feedMessage="等待 V8_feed.json";return;}
            if(file.Length>4096)throw new IOException();
            if(stamp!=file.LastWriteTimeUtc.Ticks){
                string json=File.ReadAllText(file.FullName);
                foreach(var field in new[]{"rpm","coolantC","angle720","oilKPa","fault","badCylinder"})
                    if(!json.Contains("\""+field+"\""))throw new FormatException();
                var d=JsonUtility.FromJson<V8Signal>(json);
                if(d==null||!d.Valid())throw new FormatException();
                signal=d;stamp=file.LastWriteTimeUtc.Ticks;lastChange=Time.unscaledTime;
            }
            feedMessage=Time.unscaledTime-lastChange>1.5f?"数据中断 · 已保持末帧":"本地数据流";
        } catch(Exception){feedMessage="数据异常 · 已保持末帧";}
    }
}
