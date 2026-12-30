"""Builds each ball (drilled), its core and a cutaway; exports GLB; renders previews. Run: python build.py [render]"""
import bpy, sys, math, numpy as np, json, os
from mathutils import Vector, Matrix
import cores
A=os.path.abspath('art'); IN=.0254; R=cores.R
SPEC={ # core colours and silhouettes are guesses
 'purple': dict(shape='led',rg=2.632,diff=.034,coat=0.,insert='#15131a',slug='#e8e4ee',bore='#241040',core='#e9b51f',filler='#8b8894',grips=True,file='hammer-purple-78d'),
 'nodoubt':dict(shape='nodoubt',rg=2.485,diff=.051,coat=1.,insert='#1a1c20',slug='#2546c8',bore='#1a2238',core='#d9402b',filler='#c9c5b8',grips=True,file='radical-no-doubt'),
 'house':  dict(shape='pancake',rg=2.68,diff=.008,coat=.6,insert=None,slug=None,bore='#10408f',core='#b9b4a6',filler='#d8d2c2',grips=False,file='house-ball'),
}
lin=lambda h:tuple((int(h[i:i+2],16)/255)**2.2 for i in(1,3,5))+(1,)
def clear(): bpy.ops.wm.read_factory_settings(use_empty=True)
def mesh(name,v,f,mat,uv=None,mi=None):
    m=bpy.data.meshes.new(name); m.from_pydata([tuple(x*IN for x in p) for p in v],[],f); 
    for x in (mat if isinstance(mat,list) else [mat]): m.materials.append(x)
    if uv is not None:
        l=m.uv_layers.new(name='UVMap'); 
        for poly in m.polygons:
            for li,vi in zip(poly.loop_indices,range(len(poly.vertices))): l.data[li].uv=uv[poly.index][vi]
    if mi is not None: m.polygons.foreach_set('material_index',mi)
    m.polygons.foreach_set('use_smooth',[True]*len(m.polygons)); m.update(); m.validate()
    o=bpy.data.objects.new(name,m); bpy.context.scene.collection.objects.link(o); return o
def flat(n,c,rough=.5,coat=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=lin(c); b.inputs['Roughness'].default_value=rough; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.06; return m
def cover(id,s):
    m=flat(id+'_cover','#ffffff'); t=m.node_tree; b=t.nodes['Principled BSDF']
    def img(k,nc):
        n=t.nodes.new('ShaderNodeTexImage'); n.image=bpy.data.images.load(f'{A}/{id}_{k}.png'); n.image.colorspace_settings.name='Non-Color' if nc else 'sRGB'; return n
    t.links.new(img('albedo',0).outputs[0],b.inputs['Base Color'])
    sep=t.nodes.new('ShaderNodeSeparateColor'); t.links.new(img('orm',1).outputs[0],sep.inputs[0]); t.links.new(sep.outputs[1],b.inputs['Roughness'])
    nm=t.nodes.new('ShaderNodeNormalMap'); t.links.new(img('normal',1).outputs[0],nm.inputs[1]); t.links.new(nm.outputs[0],b.inputs['Normal'])
    b.inputs['Coat Weight'].default_value=s['coat']; b.inputs['Coat Roughness'].default_value=.05; return m
def P(u,v): # texture uv -> point on the unit sphere, logo at u=.5 v=.5 facing -Y
    a=u*2*math.pi-math.pi; e=(v-.5)*math.pi; return (math.cos(e)*math.sin(a),-math.cos(e)*math.cos(a),math.sin(e))
def sphere(name,mat,nu=128,nv=64,u0=0,u1=1):
    v=[];f=[];uv=[]
    for j in range(nv+1):
        for i in range(nu+1): v.append([R*x for x in P(u0+(u1-u0)*i/nu,j/nv)])
    w=nu+1; q=lambda i,j:(u0+(u1-u0)*i/nu,j/nv)
    for j in range(nv):
        for i in range(nu):
            a=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            if j==0:a=[(i,0),(i+1,1),(i,1)]
            if j==nv-1:a=[(i,j),(i+1,j),(i,j+1)]
            f.append([y*w+x for x,y in a]); uv.append([q(*k) for k in a])
    o=mesh(name,v,f,mat,uv)
    import bmesh; b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-7); b.to_mesh(o.data); b.free(); return o
def lathe(name,prof,mat,n=48,a0=0,a1=2*math.pi):
    """prof: [(radius, height)] bottom to top"""
    full=abs(a1-a0-2*math.pi)<1e-6; v=[];f=[]
    for r,z in prof:
        for i in range(n+(0 if full else 1)): t=a0+(a1-a0)*i/n; v.append((r*math.sin(t),-r*math.cos(t),z))
    w=n if full else n+1
    for j in range(len(prof)-1):
        for i in range(n):
            k=(i+1)%n if full else i+1; f.append([j*w+i,j*w+k,(j+1)*w+k,(j+1)*w+i])
    return mesh(name,v,f,mat)
def aim(o,d): o.matrix_world=Vector((0,0,1)).rotation_difference(Vector(d)).to_matrix().to_4x4()
def holes(s):
    g=Vector((0,-math.cos(math.radians(56)),math.sin(math.radians(56)))); side=Vector((1,0,0)); up=g.cross(side)
    at=lambda a,b:(g*math.cos(a)*math.cos(b)+side*math.sin(a)*math.cos(b)+up*math.sin(b)).normalized()
    span=.60 if s['grips'] else .50
    return [('thumb',at(-span,0),.50,2.6),('middle',at(span,.150),.46 if s['grips'] else .44,2.1),('ring',at(span,-.150),.46 if s['grips'] else .44,2.1)]
def ball(id,s):
    cov=cover(id,s); bore=flat(id+'_bore',s['bore'],.55); o=sphere(id+'_ball',[cov,bore]); parts=[]
    for n,d,r,dep in holes(s):
        top=math.sqrt(R*R-(r+.07)**2)
        c=lathe('cut',[(1e-3,R-dep),(r*.7,R-dep+.05),(r,R-dep+.3),(r,top-.09),(r+.025,top-.035),(r+.075,top+.004),(r+.09,R+.3),(1e-3,R+.3)],[cov,bore])
        c.data.polygons.foreach_set('material_index',[1]*len(c.data.polygons)); aim(c,d); 
        import bmesh; b=bmesh.new(); b.from_mesh(c.data); bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-4*IN*20); bmesh.ops.contextual_create; bmesh.ops.holes_fill(b,edges=b.edges); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(c.data); b.free()
        m=o.modifiers.new('h','BOOLEAN'); m.object=c; m.operation='DIFFERENCE'; m.solver='EXACT'
        bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=me; bpy.data.objects.remove(c)
        if s['grips']:
            m=flat(id+'_'+('slug' if n=='thumb' else 'insert'),s['slug' if n=='thumb' else 'insert'],.45 if n=='thumb' else .75)
            r2=r-(.055 if n=='thumb' else .085); rec=.10
            t=lathe(n,[(r2,R-1.4),(r2,top-rec-.05),(r2+.03,top-rec),(r-.004,top-rec),(r-.004,R-1.4)],m); aim(t,d); parts.append(t)
    # true sphere normals outside, so the drilled mesh shades without dents
    me=o.data; nor=[None]*len(me.loops); 
    for p in me.polygons:
        outer=p.material_index==0
        for li in p.loop_indices: v=me.vertices[me.loops[li].vertex_index].co; nor[li]=tuple(v.normalized()) if outer else tuple(me.corner_normals[li].vector)
    me.normals_split_custom_set(nor)
    # pin: the coloured dot over the core axis
    for t in parts: t.parent=o
    return o
def cutaway(id,s):
    k=cores.solve(s['shape'],s['rg'],s['diff']); pts=cores.SHAPES[s['shape']]['pts']; a,b,sh=k['a'],k['b'],k['shell']; ri=R-sh
    cov=cover(id,s); u0,u1=.62,1.36; root=bpy.data.objects.new(id+'_cutaway',None); bpy.context.scene.collection.objects.link(root)
    out=[sphere(id+'_shell',cov,96,48,u0,u1)]
    prof=[(max(r*b,1e-3),z*a) for z,r in pts][::-1]
    z=np.array([p[1] for p in prof]); r=np.array([p[0] for p in prof]); zz=np.linspace(z[0],z[-1],140); rr=np.interp(zz,z,r)
    ker=np.array([1,2,3,2,1])/9; sm=np.convolve(np.pad(rr,2,'edge'),ker,'valid'); sm[0]=sm[-1]=1e-3
    core=lathe(id+'_core',list(zip(sm,zz)),flat(id+'_coremat',s['core'],.38,.3),72); out.append(core)
    sc=flat(id+'_shellcut',{'purple':'#4a1a86','nodoubt':'#1f3f9e','house':'#1a56ad'}[id],.45); fi=flat(id+'_filler',s['filler'],.7)
    for u in(u0,u1):
        t=u*2*math.pi-math.pi; d=(math.sin(t),-math.cos(t)); n=160
        for (lo,hi,m,nm) in ((lambda z:np.interp(z,zz,sm,left=0,right=0),lambda z:math.sqrt(max(ri*ri-z*z,0)),fi,'fill'),(lambda z:math.sqrt(max(ri*ri-z*z,0)),lambda z:math.sqrt(max(R*R-z*z,0)),sc,'skin')):
            v=[];f=[]
            for i in range(n+1):
                h=-R*math.cos(math.pi*i/n)
                for x in(lo(h),max(lo(h),hi(h))): v.append((x*d[0],x*d[1],h))
            for i in range(n): f.append([2*i,2*i+1,2*i+3,2*i+2])
            out.append(mesh(f'{id}_{nm}',v,f,m))
    pin=lathe(id+'_pin',[(.22,a*.97),(.22,R+.004),(1e-3,R+.006)],flat(id+'_pinmat','#f2d13a' if id!='nodoubt' else '#e8662c',.4),24); out.append(pin)
    for o in out: o.parent=root
    return root,core,k
def tree(o): return [o]+[y for c in o.children for y in tree(c)]
def export(objs,path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        for x in tree(o): x.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path,use_selection=True,export_format='GLB',export_image_format='JPEG',export_image_quality=90,export_apply=True)
def stage(cam,look,lens=60):
    sc=bpy.context.scene; W=bpy.data.worlds.new('w'); sc.world=W; W.use_nodes=True; W.node_tree.nodes['Background'].inputs[0].default_value=(.045,.05,.06,1)
    fl=flat('floor','#b98650',.22,.8); t=fl.node_tree; b=t.nodes['Principled BSDF']; co=t.nodes.new('ShaderNodeTexCoord'); mp=t.nodes.new('ShaderNodeMapping'); t.links.new(co.outputs['Object'],mp.inputs[0])
    br=t.nodes.new('ShaderNodeTexBrick'); mp.inputs['Rotation'].default_value=(0,0,math.pi/2); t.links.new(mp.outputs[0],br.inputs[0])
    for k,v in(('Scale',1),('Mortar Size',.0006),('Brick Width',1.1),('Row Height',.027)): br.inputs[k].default_value=v
    br.inputs['Color1'].default_value=lin('#c99659'); br.inputs['Color2'].default_value=lin('#a8733c'); br.inputs['Mortar'].default_value=lin('#4a2f18')
    m2=t.nodes.new('ShaderNodeMapping'); m2.inputs['Scale'].default_value=(260,7,1); t.links.new(co.outputs['Object'],m2.inputs[0]); no=t.nodes.new('ShaderNodeTexNoise'); no.inputs['Detail'].default_value=8; t.links.new(m2.outputs[0],no.inputs[0])
    mx=t.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=.55; t.links.new(br.outputs[0],mx.inputs[6]); t.links.new(no.outputs[0],mx.inputs[7]); t.links.new(mx.outputs[2],b.inputs['Base Color'])
    bpy.ops.mesh.primitive_plane_add(size=8,location=(0,0,-R*IN)); bpy.context.object.data.materials.append(fl)
    for loc,size,e,c in (((-.7,-.5,1.1),(.9,.35),16,(1,.93,.84)),((.9,-.2,.8),(.25,1.),9,(.8,.9,1)),((0,1.1,.7),(1.8,.18),14,(1,.95,.9))):
        l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size,l.size_y=size; l.energy=e; l.color=c; o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    c=bpy.data.cameras.new('c'); c.lens=lens; o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); o.location=cam; o.rotation_euler=(Vector(look)-Vector(cam)).to_track_quat('-Z','Y').to_euler(); sc.camera=o
    c.dof.use_dof=True; c.dof.focus_distance=(Vector(look)-Vector(cam)).length-.08; c.dof.aperture_fstop=5.6
def render(path,spp=96,w=1500,h=720):
    sc=bpy.context.scene; r=sc.render; r.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=spp; sc.cycles.use_denoising=True; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
    r.resolution_x,r.resolution_y=w,h; r.filepath=path; r.image_settings.file_format='JPEG'; r.image_settings.quality=92; bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    os.makedirs('glb',exist_ok=True); os.makedirs('renders',exist_ok=True); info={}
    for id,s in SPEC.items():
        clear(); o=ball(id,s); root,core,k=cutaway(id,s); info[s['file']]=dict(k,shape_is_guess=True)
        export([o,root],os.path.abspath(f"glb/{s['file']}.glb")); print(id,len(o.data.polygons),k)
    json.dump(info,open('glb/cores.json','w'),indent=1)
    if 'render' in sys.argv:
        q=int(os.environ.get('SPP','64'))
        for kind in os.environ.get('KIND','balls,cores').split(','):
            clear()
            for i,(id,s) in enumerate(SPEC.items()):
                o=ball(id,s) if kind=='balls' else cutaway(id,s)[0]
                o.location=((i-1)*.255,0,0)
                o.rotation_euler=(math.radians(18),0,math.radians((1-i)*12)) if kind=='balls' else (0,0,math.radians((1-i)*8-4))
            stage((0,-1.25,.50) if kind=='balls' else (0,-1.3,.30),(0,0,-.012)); render(os.path.abspath(f'renders/{kind}.jpg'),q)
