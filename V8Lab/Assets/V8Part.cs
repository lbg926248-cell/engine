using UnityEngine;
public class V8Part : MonoBehaviour {
    public int systemId, cylinder;
    public bool shell;
    public string jointName;
    public Vector3[] positions, scales;
    public Quaternion[] rotations;
    MaterialPropertyBlock props;
    float previous=-20f;
    public void Apply(float degrees) {
        if(positions==null||positions.Length<145) return;
        float t=Mathf.Repeat(degrees,720f)*.2f;
        int i=Mathf.Min(143,(int)t); float k=t-i;
        transform.localPosition=Vector3.LerpUnclamped(positions[i],positions[i+1],k);
        transform.localRotation=Quaternion.SlerpUnclamped(rotations[i],rotations[i+1],k);
        transform.localScale=Vector3.LerpUnclamped(scales[i],scales[i+1],k);
    }
    public void Tint(float t){
        if(previous==t)return;
        if(props==null)props=new MaterialPropertyBlock();
        props.SetFloat("_Emphasis",t);
        GetComponent<MeshRenderer>().SetPropertyBlock(props);previous=t;
    }
}
