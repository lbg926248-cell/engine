using UnityEngine;
using UnityEngine.UI;

// A single vector layer for the workshop's rings, timeline and telemetry graphs.
public class V8Plot : MaskableGraphic{
    public System.Action<VertexHelper> draw;
    protected override void OnPopulateMesh(VertexHelper v){v.Clear();if(draw!=null)draw(v);}
    public static void Line(VertexHelper vh,float x,float y,float u,float v,float w,Color32 c){
        int n=vh.currentVertCount;
        Vector2 a=new Vector2(x,-y),b=new Vector2(u,-v),t=(b-a).normalized;
        Vector2 h=new Vector2(-t.y,t.x)*(w*.5f);
        vh.AddVert(a-h,c,Vector2.zero);vh.AddVert(a+h,c,Vector2.zero);
        vh.AddVert(b+h,c,Vector2.zero);vh.AddVert(b-h,c,Vector2.zero);
        vh.AddTriangle(n,n+1,n+2);vh.AddTriangle(n,n+2,n+3);
    }
    public static void Arc(VertexHelper v,float x,float y,float r,float a,float b,float w,Color32 c){
        int n=Mathf.Max(2,Mathf.CeilToInt((b-a)*r/4));
        for(int i=0;i<n;i++){
            var l=a+(b-a)*i/n;var t=a+(b-a)*(i+1)/n;
            Line(v,x+Mathf.Cos(l)*r,y+Mathf.Sin(l)*r,x+Mathf.Cos(t)*r,y+Mathf.Sin(t)*r,w,c);
        }
    }
}
