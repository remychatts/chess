"""blender -b chess.blend -P scripts/export.py"""
import bpy, gzip, json, numpy as np
from pathlib import Path
out = Path("public/models")
out.mkdir(parents=True, exist_ok=True)
materials = [m.name for m in bpy.data.materials]
def array(seq, key, width, dtype=np.float32):
    a=np.empty(len(seq)*width,dtype)
    seq.foreach_get(key,a)
    return a.reshape(-1,width)
def mesh(obj,local=False):
    evaluated=obj.evaluated_get(graph)
    m=evaluated.to_mesh()
    if not local: m.transform(evaluated.matrix_world)
    m.calc_loop_triangles()
    t=m.loop_triangles
    pos=array(m.vertices,'co',3)[array(t,'vertices',3,np.int32).flatten()]
    normal=array(m.corner_normals,'vector',3)[array(t,'loops',3,np.int32).flatten()]
    ids=np.array([materials.index(mat.name) if mat else 0 for mat in m.materials] or [0])
    mat=ids[array(t,'material_index',1,np.int32)].repeat(3,axis=0)
    evaluated.to_mesh_clear()
    return np.column_stack((pos,normal,mat))
def save(name,data):
    lo=data[:,:3].min(axis=0)
    scale=(data[:,:3].max(axis=0)-lo)/65535
    pos=np.rint((data[:,:3]-lo)/scale).astype('<u2')
    norm=np.rint(data[:,3:6]*127).astype('i1')
    packed=np.column_stack((pos.view('u1'),norm.view('u1'),data[:,6].astype('u1')))
    vertices,index=np.unique(packed.view('V10').ravel(),return_inverse=True)
    header=json.dumps([list(lo),list(scale),len(vertices),materials]).encode()+b'\n'
    with gzip.GzipFile(out/(name+'.bin'), 'wb',compresslevel=5,mtime=0) as f:
        f.write(header+vertices.tobytes()+index.astype('<u4' if len(vertices)>65535 else '<u2').tobytes())
    print(name,len(index)//3,lo,lo+scale*65535,flush=True)
def scene(s):
    bpy.context.window.scene=s
    return bpy.context.evaluated_depsgraph_get()
s=bpy.data.scenes[-1]
graph=scene(s)
cols=list(s.collection.children)
seen=set()
for o in cols[0].objects:
    if o.data in seen:continue
    seen.add(o.data)
    save(o.name.split('| ')[1][:2],mesh(o,True))
for sq in ['a1','b1']:save(sq+'tile',mesh(s.objects['Hatch_'+sq+'_S'],True))
for i,c in enumerate(cols[2:6]):
    save('arena'+str(i),np.vstack([mesh(o) for o in c.objects]))
for i,s in enumerate(list(bpy.data.scenes)[:13]):
    graph=scene(s)
    c=next(c for c in s.collection.children if c.name.startswith(('White','Black')))
    save('portrait'+str(i),np.vstack([mesh(o) for o in c.all_objects if o.type in ('MESH','CURVE','FONT','SURFACE')]))
