// Escribe data.fun y MeshBlob.fun con las clases del propio juego, y los vuelve a leer para comprobarlos.
using System; using System.IO; using System.Linq; using System.Text.Json; using System.Runtime.InteropServices; using System.Runtime.Serialization; using System.Runtime.Serialization.Formatters.Binary;
using SH=SerializationHelper; using SD=SerializationHelper.CustomStageData;
static class P {
  static T New<T>() => (T)FormatterServices.GetUninitializedObject(typeof(T));
  static SH.LVector3 V(float x,float y,float z){ SH.LVector3 v=default; v.x=x;v.y=y;v.z=z; return v; }
  static SH.LTransform T(float[] a){ var t=New<SH.LTransform>(); t.position=V(a[0],a[1],a[2]); t.scale=V(1,1,1); var q=New<SH.LQuaternion>(); q.i=a[3];q.j=a[4];q.k=a[5];q.w=a[6]; t.rotation=q; return t; }
  static SH.LTransform Id()=>T(new float[]{0,0,0,0,0,0,1});
  static SH.CustomStageMesh Mesh(BinaryReader r,int id){ int n=r.ReadInt32(),k=r.ReadInt32(); var m=New<SH.CustomStageMesh>(); m.meshID=id; m.vertices=new SH.LVector3[n]; m.normals=new SH.LVector3[n]; m.uvs=new SH.LVector2[n];
    for(int i=0;i<n;i++) m.vertices[i]=V(r.ReadSingle(),r.ReadSingle(),r.ReadSingle()); for(int i=0;i<n;i++) m.normals[i]=V(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
    for(int i=0;i<n;i++){ SH.LVector2 u=default; u.x=r.ReadSingle();u.y=r.ReadSingle(); m.uvs[i]=u; } m.triangles=new int[k]; for(int i=0;i<k;i++) m.triangles[i]=r.ReadInt32(); return m; }
  static SH.CustomStageMesh Ref(int id){ var m=New<SH.CustomStageMesh>(); m.meshID=id; return m; }
  static SH.TerrainObjectSerializable Ter(int id,float r,float g,float b,int phys){ var t=New<SH.TerrainObjectSerializable>(); t._mesh=Ref(id); t._meshTransform=Id(); t._terrainSurface=(int)SD.TerrainTextureType.COLOR; t._terrainSurfacePhysics=phys;
    var m=New<SH.MaterialObjectSerializable>(); m._textureName=""; var c=New<SH.LColor>(); c.r=r;c.g=g;c.b=b;c.a=1; m._color=c; t._materialData=m; return t; }
  class B:SerializationBinder{ public override Type BindToType(string a,string t)=>Type.GetType(t+", "+typeof(SH).Assembly.FullName); }
  static object Back(string f){ using var s=File.OpenRead(f); return new BinaryFormatter{Binder=new B()}.Deserialize(s); }
  static void Main(string[] a){
    var src=a[0]; var dst=a[1]; Directory.CreateDirectory(dst); var j=JsonDocument.Parse(File.ReadAllText(src+"/stage.json")).RootElement; float[] A(JsonElement e)=>e.EnumerateArray().Select(x=>x.GetSingle()).ToArray();
    using var br=new BinaryReader(File.OpenRead(src+"/meshes.bin")); var blob=New<SH.MeshBlobSerializable>(); blob._meshData=Enumerable.Range(1,4).Select(i=>Mesh(br,i)).ToArray();
    var d=New<SD>(); d._uniqueMeshIds=new[]{1,2,3,4};
    var road=New<SH.RoadObject.RoadObjectSerializable>(); road._mesh=Ref(1); road._meshTransform=Id(); road._roadSurface=(int)SD.ROAD_SURFACE.GRAVEL; road._physicsMaterial=(int)SD.PHYSICS_SURFACE.DIRT; d._roads=new[]{road};
    d._terrainMeshes=new[]{Ter(2,.86f,.62f,.38f,(int)SD.PHYSICS_SURFACE_Terrain.GRASS),Ter(3,.78f,.68f,.52f,(int)SD.PHYSICS_SURFACE_Terrain.GRAVEL)};
    var w=New<SH.GameMeshSerializable>(); w._mesh=Ref(4); w._meshTransform=Id(); d._water=w; d.waterType=(int)SD.TerrainTextureType.SARDINIA;
    d._waypointSystem=New<SH.WaypointSystem>(); d._waypointSystem._waypoints=j.GetProperty("wp").EnumerateArray().Select(e=>{var p=A(e);var x=New<SH.WaypointSystem.Waypoint>();x.position=V(p[0],p[1],p[2]);x.range=17;return x;}).ToArray();
    d._carStartTransform=T(A(j.GetProperty("start"))); d._carEndTransform=T(A(j.GetProperty("end"))); d._timingGateStart=T(A(j.GetProperty("gs"))); d._timingGateEnd=T(A(j.GetProperty("ge")));
    var lo=A(j.GetProperty("lo")); var hi=A(j.GetProperty("hi")); d.boundCenter=V((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,(lo[2]+hi[2])/2); d.boundSize=V(hi[0]-lo[0],hi[1]-lo[1],hi[2]-lo[2]);
    d._props=new SH.PropObjectSerializable[0]; d._dollyCams=new SH.LDolly[0];   // el cargador no comprueba si son nulos
    foreach(var (n,o) in new (string,object)[]{("data.fun",d),("MeshBlob.fun",blob)}){ using var s=File.Create(dst+"/"+n); new BinaryFormatter().Serialize(s,o); }
    foreach(var n in new[]{"data.fun","MeshBlob.fun"}) Console.WriteLine($"{n}: {new FileInfo(dst+"/"+n).Length/1048576.0:F2} MB");
    var t0=DateTime.Now; var D=(SD)Back(dst+"/data.fun"); var M=(SH.MeshBlobSerializable)Back(dst+"/MeshBlob.fun"); Console.WriteLine($"leído en {(DateTime.Now-t0).TotalSeconds:F1} s");
    bool ok=M._meshData.Length==D._uniqueMeshIds.Length && D._props!=null && D._dollyCams!=null && D._waypointSystem._waypoints.Length==d._waypointSystem._waypoints.Length;
    foreach(var m in M._meshData) ok&=m.vertices.Length==m.normals.Length&&m.vertices.Length==m.uvs.Length&&m.triangles.Length%3==0&&m.triangles.Max()<m.vertices.Length&&m.triangles.Min()>=0&&m.vertices.All(v=>float.IsFinite(v.x+v.y+v.z))&&m.normals.All(v=>float.IsFinite(v.x+v.y+v.z));
    foreach(var id in D._roads.Select(r=>r._mesh.meshID).Concat(D._terrainMeshes.Select(t=>t._mesh.meshID)).Append(D._water._mesh.meshID)) ok&=D._uniqueMeshIds.Contains(id);
    Console.WriteLine(ok?"comprobación correcta: "+string.Join(", ",M._meshData.Select(m=>m.vertices.Length+" vértices")):"FALLO"); }
}
