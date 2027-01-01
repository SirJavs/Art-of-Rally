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
  static SH.MaterialObjectSerializable Pintura(string png,bool recorta){ var m=New<SH.MaterialObjectSerializable>(); m._textureName=png; m._useCustomTexture=true; m.texScale=U(1,1); m.wrapMode=m.wrapModeU=m.wrapModeV=1; m._culling=2; m.cutoutValue=.5f; m._cutoutDissolve=recorta; var c=New<SH.LColor>(); c.r=c.g=c.b=c.a=1; m._color=c; return m; }
  static SH.LVector2 U(float x,float y){ SH.LVector2 v=default; v.x=x; v.y=y; return v; }
  class Pieza{ public SH.CustomStageMesh malla; public SH.GameLODInfo lejos; public SH.MaterialObjectSerializable pintura; public float[] choque; public float[][] cajas; public float radio, alto; }

  static void Main(string[] a){
    var src=a[0]; var dst=a[1]; Directory.CreateDirectory(dst); var j=JsonDocument.Parse(File.ReadAllText(src+"/stage.json")).RootElement; float[] A(JsonElement e)=>e.EnumerateArray().Select(x=>x.GetSingle()).ToArray();
    using var br=new BinaryReader(File.OpenRead(src+"/meshes.bin")); 
    // Orden de las mallas: carretera, terreno, añadidos (puente, quitamiedos...) y agua.
    var extras=j.TryGetProperty("extras",out var ex)?ex.EnumerateArray().Select(A).ToArray():new[]{new[]{.78f,.68f,.52f}}; int nb=3+extras.Length; var firme=j.TryGetProperty("firme",out var fi)?A(fi):new float[]{(int)SD.ROAD_SURFACE.GRAVEL,(int)SD.PHYSICS_SURFACE.DIRT};
    var mallas=Enumerable.Range(1,nb).Select(i=>Mesh(br,i)).ToList();
    var d=New<SD>();
    var road=New<SH.RoadObject.RoadObjectSerializable>(); road._mesh=Ref(1); road._meshTransform=Id(); road._roadSurface=(int)firme[0]; road._physicsMaterial=(int)firme[1]; d._roads=new[]{road};
    var suelo=Ter(2,1,1,1,(int)SD.PHYSICS_SURFACE_Terrain.GRASS); suelo._terrainSurface=(int)SD.TerrainTextureType.CUSTOM; suelo._materialData=Pintura("suelo",false); suelo._materialData._color=null;   // con color, el juego descarta la textura
    d._terrainMeshes=extras.Select((c,i)=>Ter(3+i,c[0],c[1],c[2],(int)SD.PHYSICS_SURFACE_Terrain.GRAVEL)).Prepend(suelo).ToArray();
    var w=New<SH.GameMeshSerializable>(); w._mesh=Ref(nb); w._meshTransform=Id(); d._water=w; d.waterType=(int)SD.TerrainTextureType.SARDINIA;
    // En los tramos propios el juego multiplica su distancia límite (la normal es con 1) por este valor.
    d._waypointSystem=New<SH.WaypointSystem>(); d._waypointSystem._waypoints=j.GetProperty("wp").EnumerateArray().Select(e=>{var p=A(e);var x=New<SH.WaypointSystem.Waypoint>();x.position=V(p[0],p[1],p[2]);x.range=1;return x;}).ToArray();
    d._carStartTransform=T(A(j.GetProperty("start"))); d._carEndTransform=T(A(j.GetProperty("end"))); d._timingGateStart=T(A(j.GetProperty("gs"))); d._timingGateEnd=T(A(j.GetProperty("ge")));
    var lo=A(j.GetProperty("lo")); var hi=A(j.GetProperty("hi")); d.boundCenter=V((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,(lo[2]+hi[2])/2); d.boundSize=V(hi[0]-lo[0],hi[1]-lo[1],hi[2]-lo[2]);
    d._props=new SH.PropObjectSerializable[0];   // el cargador no comprueba si es nulo
    // Cámaras de la presentación: el juego las busca por nombre.
    d._dollyCams=j.GetProperty("cams").EnumerateArray().Select(e=>{ var x=New<SH.LDolly>(); var v=e.EnumerateArray().Skip(1).Select(q=>q.GetSingle()).ToArray(); var t=T(v); x.dollyName=e[0].GetString(); x.position=t.position; x.rotation=t.rotation; x.scale=t.scale; return x; }).ToArray();
    // Decorado: cada pieza comparte malla, pintura y distancia, porque el juego agrupa por ellas al dibujar.
    using var bd=new BinaryReader(File.OpenRead(src+"/decorado.bin")); int np=bd.ReadInt32(),no=bd.ReadInt32(); var info=JsonDocument.Parse(File.ReadAllText(src+"/decorado.json")).RootElement.GetProperty("piezas"); var fija=Pintura("paleta",false); var recorta=Pintura("paleta",true);
    var piezas=new Pieza[np]; for(int i=0;i<np;i++){ var m=Mesh(bd,nb+1+i); mallas.Add(m); var l=New<SH.GameLODInfo>(); l.minRenderDist=0; l.maxRenderDist=info[i].GetProperty("lejos").GetSingle(); l.blendRenderDist=3; var ch=info[i].GetProperty("choque");
      piezas[i]=new Pieza{malla=Ref(nb+1+i),lejos=l,pintura=info[i].GetProperty("recorta").GetBoolean()?recorta:fija,choque=ch.ValueKind==JsonValueKind.Null?null:A(ch),cajas=info[i].TryGetProperty("cajas",out var cj)?cj.EnumerateArray().Select(A).ToArray():new float[0][],radio=m.vertices.Max(v=>MathF.Sqrt(v.x*v.x+v.z*v.z)),alto=m.vertices.Max(v=>MathF.Abs(v.y))}; }
    var uno=V(1,1,1); d._vegetationObjects=new SH.GameFullObjectSerializable[no]; int choques=0;
    for(int i=0;i<no;i++){ var f=new float[7]; for(int k=0;k<7;k++) f[k]=bd.ReadSingle(); var p=piezas[(int)f[0]]; float g=f[4]/2,e=f[5]; var t=T(new[]{f[1],f[2],f[3],0,MathF.Sin(g),0,MathF.Cos(g)}); t.scale=V(e,e,e);
      var o=New<SH.GameFullObjectSerializable>(); var gm=New<SH.GameMeshSerializable>(); gm._mesh=p.malla; gm._meshTransform=t; gm._materialData=p.pintura; o.mesh=gm; o.lodInfo=p.lejos; o.boundCenter=V(f[1],f[2],f[3]); o.boundSize=V(2*p.radio*e,2*p.alto*e,2*p.radio*e);
      if(f[6]>0&&p.choque!=null){ var c=New<SH.GameColliderSerializable>(); c.transform=t; c.meshID=-1; c.type=(int)p.choque[0]; c.scale=uno; c.direction=1; choques++;
        if(c.type==1){ c.scale=V(p.choque[1],p.choque[2],p.choque[3]); c.offset=V(p.choque.Length>4?p.choque[4]:0,p.choque[2]/2-4,0); } else if(c.type==2){ c.radius=p.choque[1]; c.offset=V(0,p.choque[2],0); } else { c.radius=p.choque[1]; c.height=p.choque[2]; c.offset=V(0,p.choque[2]/2,0); }
        o.colliders=new[]{c}; }
      // Cajas sueltas en coordenadas del mapa (x, alto, z, giro, ancho, alto, fondo): los edificios de un mismo grupo.
      if(f[6]>0&&p.cajas.Length>0){ o.colliders=p.cajas.Select(q=>{ var c=New<SH.GameColliderSerializable>(); c.transform=T(new[]{q[0],q[1],q[2],0,MathF.Sin(q[3]/2),0,MathF.Cos(q[3]/2)}); c.meshID=-1; c.type=1; c.direction=1; c.scale=V(q[4],q[5],q[6]); c.offset=V(0,0,0); choques++; return c; }).ToArray(); }
      d._vegetationObjects[i]=o; }
    d._uniqueMeshIds=Enumerable.Range(1,mallas.Count).ToArray(); var blob=New<SH.MeshBlobSerializable>(); blob._meshData=mallas.ToArray();
    foreach(var (n,o) in new (string,object)[]{("data.fun",d),("MeshBlob.fun",blob)}){ using var s=File.Create(dst+"/"+n); new BinaryFormatter().Serialize(s,o); }
    foreach(var n in new[]{"suelo.png","paleta.png"}) File.Copy(src+"/"+n,dst+"/"+n,true);
    foreach(var n in new[]{"data.fun","MeshBlob.fun","suelo.png","paleta.png"}) Console.WriteLine($"{n}: {new FileInfo(dst+"/"+n).Length/1048576.0:F2} MB");
    var D=(SD)Back(dst+"/data.fun"); var M=(SH.MeshBlobSerializable)Back(dst+"/MeshBlob.fun"); var O=D._vegetationObjects; var ids=D._uniqueMeshIds;
    bool ok=M._meshData.Length==ids.Length && D._props!=null && D._dollyCams.Length==6 && D._waypointSystem._waypoints.All(x=>x.range==1);
    foreach(var m in M._meshData) ok&=m.vertices.Length==m.normals.Length&&m.vertices.Length==m.uvs.Length&&m.triangles.Length%3==0&&m.triangles.Max()<m.vertices.Length&&m.triangles.Min()>=0&&m.vertices.All(v=>float.IsFinite(v.x+v.y+v.z))&&m.normals.All(v=>float.IsFinite(v.x+v.y+v.z));
    foreach(var id in D._roads.Select(r=>r._mesh.meshID).Concat(D._terrainMeshes.Select(t=>t._mesh.meshID)).Concat(O.Select(o=>o.mesh._mesh.meshID)).Append(D._water._mesh.meshID)) ok&=ids.Contains(id);
    int grupos=O.Select(o=>(o.mesh._mesh.meshID,(object)o.lodInfo,(object)o.mesh._materialData)).Distinct().Count(); ok&=grupos==np;
    foreach(var o in O) ok&=MathF.Abs(o.boundCenter.x-(lo[0]+hi[0])/2)<(hi[0]-lo[0])/2&&MathF.Abs(o.boundCenter.z-(lo[2]+hi[2])/2)<(hi[2]-lo[2])/2;
    Console.WriteLine((ok?"comprobación correcta: ":"FALLO: ")+$"{M._meshData.Sum(m=>m.vertices.Length)} vértices, {O.Length} objetos en {grupos} grupos, {choques} con choque"); if(!ok) Environment.Exit(1); }
}
