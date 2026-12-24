using System;
using System.IO;
using System.Collections.Generic;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.Rendering;

public static class BuildLab {
    const string scene="Assets/V8Lab.unity";
    static string ReadString(BinaryReader br){return Encoding.UTF8.GetString(br.ReadBytes(br.ReadInt32()));}
    static Vector3 V(BinaryReader br){return new Vector3(br.ReadSingle(),br.ReadSingle(),br.ReadSingle());}
    static Transform Child(string name,Transform parent){
        var go=new GameObject(name);go.transform.SetParent(parent,false);return go.transform;
    }
    [MenuItem("V8 Lab/Generate assembly from Blender data")]
    public static void Assemble(){
        var sc=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        var cam=new GameObject("Camera • PC").AddComponent<Camera>();
        cam.tag="MainCamera";cam.clearFlags=CameraClearFlags.SolidColor;
        cam.backgroundColor=new Color32(10,17,25,255);cam.fieldOfView=28;cam.nearClipPlane=.03f;
        cam.transform.position=new Vector3(0,1.4f,-2.6f);
        var app=new GameObject("V8 • 数字孪生检修台").AddComponent<V8Lab>();
        var pose=Child("V8 | 旋转与缩放",app.transform);
        app.pose=pose;app.eye=cam;
        pose.localPosition=new Vector3(-.416f,1.40f,0);
        pose.localRotation=Quaternion.Euler(-23,43,0);
        var root=Child("V8 | 检修总成",pose);root.localPosition=Vector3.down*.271f;
        if(!AssetDatabase.IsValidFolder("Assets/Generated"))AssetDatabase.CreateFolder("Assets","Generated");
        var mat=new Material(Shader.Find("V8/Alloy"));
        mat.name="V8 Alloy";AssetDatabase.CreateAsset(mat,"Assets/Generated/Alloy.mat");
        var gl=new Dictionary<int,Transform>();int triangles=0,count=0,animated=0;
        using(var br=new BinaryReader(File.OpenRead("Assets/Editor/V8.parts"))){
            if(br.ReadInt32()!=82026)throw new InvalidDataException();
            count=br.ReadInt32();
            for(int i=0;i<count;i++){
                var system=ReadString(br);int id=br.ReadInt32();bool shell=br.ReadInt32()!=0;
                int cyl=br.ReadInt32();string name=ReadString(br);
                if(!gl.ContainsKey(id))gl[id]=Child(id.ToString("D2")+" "+system,root);
                var t=Child((cyl==0?"":cyl+" 缸 · ")+name+" #"+i,gl[id]);
                var part=t.gameObject.AddComponent<V8Part>();
                part.systemId=id;part.shell=shell;part.cylinder=cyl;part.jointName=name;
                int frames=br.ReadInt32();
                if(frames>0){
                    animated++;
                    part.positions=new Vector3[frames];part.rotations=new Quaternion[frames];part.scales=new Vector3[frames];
                    for(int k=0;k<frames;k++){
                        part.positions[k]=V(br);
                        part.rotations[k]=new Quaternion(br.ReadSingle(),br.ReadSingle(),br.ReadSingle(),br.ReadSingle());
                        part.scales[k]=V(br);
                    }
                    part.Apply(0);
                }
                var m=new Mesh();m.name="V8_"+i;
                int nv=br.ReadInt32(),ni=br.ReadInt32();triangles+=ni/3;
                if(nv>65535)m.indexFormat=IndexFormat.UInt32;
                var vertices=new Vector3[nv];var normals=new Vector3[nv];var colors=new Color32[nv];
                for(int k=0;k<nv;k++){
                    vertices[k]=V(br);normals[k]=V(br);colors[k]=new Color32(br.ReadByte(),br.ReadByte(),br.ReadByte(),br.ReadByte());
                }
                int[] ix=new int[ni];Buffer.BlockCopy(br.ReadBytes(4*ni),0,ix,0,ni*4);
                m.vertices=vertices;m.normals=normals;m.colors32=colors;m.triangles=ix;m.RecalculateBounds();
                if(i==0)AssetDatabase.CreateAsset(m,"Assets/Generated/Assembly.asset");
                else AssetDatabase.AddObjectToAsset(m,"Assets/Generated/Assembly.asset");
                t.gameObject.AddComponent<MeshFilter>().sharedMesh=m;
                var rr=t.gameObject.AddComponent<MeshRenderer>();rr.sharedMaterial=mat;
                rr.shadowCastingMode=ShadowCastingMode.Off;rr.receiveShadows=false;
            }
            if(br.BaseStream.Position!=br.BaseStream.Length)throw new InvalidDataException();
        }
        Debug.Log("V8 DATA groups="+gl.Count+" meshes="+count+" triangles="+triangles+" animated="+animated);
        if(gl.Count!=11||triangles<100000||animated<100)throw new Exception("Assembly incomplete");
        PlayerSettings.companyName="V8 Lab";PlayerSettings.productName="V8 Lab";
        PlayerSettings.defaultScreenWidth=1440;PlayerSettings.defaultScreenHeight=810;
        PlayerSettings.fullScreenMode=FullScreenMode.Windowed;PlayerSettings.resizableWindow=true;
        PlayerSettings.runInBackground=true;
        AssetDatabase.SaveAssets();
        EditorSceneManager.SaveScene(sc,scene);
        EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(scene,true)};
        Compile();
    }
    [MenuItem("V8 Lab/Build Windows demo")]
    public static void Compile(){
        var path=Path.GetFullPath("../V8_Windows/V8Lab.exe");
        Directory.CreateDirectory(Path.GetDirectoryName(path));
        var r=BuildPipeline.BuildPlayer(new[]{scene},path,BuildTarget.StandaloneWindows64,BuildOptions.None);
        if(r.summary.result!=BuildResult.Succeeded)throw new Exception(r.summary.result.ToString());
        Debug.Log("V8 BUILD OK "+r.summary.totalSize);
    }
}
