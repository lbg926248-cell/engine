Shader "V8/Alloy" {
 Properties { _Emphasis ("Emphasis",Float)=0 }
 SubShader { Tags { "RenderType"="Opaque" }
  Pass {
   CGPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #pragma multi_compile_instancing
   #include "UnityCG.cginc"
   struct app {float4 vertex:POSITION;float3 normal:NORMAL;float4 color:COLOR;UNITY_VERTEX_INPUT_INSTANCE_ID};
   struct info {float4 pos:SV_POSITION;float3 n:TEXCOORD0;float3 eye:TEXCOORD1;float4 colour:COLOR0; UNITY_VERTEX_OUTPUT_STEREO};
   float _Emphasis, _V8Crop;
   info vert(app v){
    info o; UNITY_SETUP_INSTANCE_ID(v);UNITY_INITIALIZE_OUTPUT(info,o);UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
    o.pos=UnityObjectToClipPos(v.vertex);o.n=UnityObjectToWorldNormal(v.normal);
    o.eye=WorldSpaceViewDir(v.vertex);o.colour=v.color;return o;
   }
   float strip(float v, float a, float w){return 1.-smoothstep(w*.18,w,abs(v-a));}
   fixed4 frag(info i):SV_Target{
    UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
    if(_V8Crop>.5){
      float2 xy=(i.pos.xy-_ScreenParams.xy*.5)/min(_ScreenParams.x/1600.,_ScreenParams.y/900.);
      #if !UNITY_UV_STARTS_AT_TOP
      xy.y=-xy.y;
      #endif
      clip(min(275.-abs(xy.y),min(xy.x+770.,190.-xy.x)));
    }
    float3 n=normalize(i.n), v=normalize(i.eye),r=reflect(-v,n);
    float3 b=i.colour.rgb;
    float m=i.colour.a;
    float key=saturate(dot(n,normalize(float3(-.65,.85,-.65))));
    float fill=saturate(dot(n,normalize(float3(.6,.4,-.8))));
    float rim=pow(1-saturate(dot(n,v)),3);
    float3 diffuse=b*(.14+.16*(n.y+.5)+.77*key+.39*fill);
    float3 env=lerp(float3(.08,.09,.12),float3(.53,.62,.77),smoothstep(-.85,.86,r.y));
    env+=float3(1.,.91,.8)*strip(r.x-.34*r.y,-.5,.24)*smoothstep(-.25,.36,r.y)*1.6;
    env+=float3(.77,.9,1)*strip(r.x+.15*r.y,.62,.235)*1.15;
    env+=float3(.61,.74,.91)*strip(r.y,-.45,.14)*.56;
    env+=float3(.8,.92,1)*strip(r.y,.63,.12)*1.85;
    float3 col=diffuse*(1-.64*m)+env*lerp(.022.xxx,b,m)*(.27+.73*m);
    col+=float3(.45,.65,.8)*rim*(.18+.3*m);
    if(_Emphasis>0) col=lerp(col,float3(.05,.9,.76)*(.48+.45*key)+rim*.35,_Emphasis);
    if(_Emphasis<0) col=lerp(col,float3(1.2,.13,.015)*(.45+.65*key)+rim*.25,-_Emphasis);
    col=col*(1+.23*col)/(1+.56*col);
    #if defined(UNITY_COLORSPACE_GAMMA)
    col=LinearToGammaSpace(col);
    #endif
    return float4(col,1);
   }
   ENDCG
  }
 }
}
