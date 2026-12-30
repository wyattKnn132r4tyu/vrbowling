"""Models the alley, bakes its light in Cycles, writes GLB + light atlases + a reflection panorama. Needs `pip install bpy numpy pillow`.
Units metres. Blender x right, y toward the pins, z up (becomes -z forward in Godot)."""
import bpy, math, os, sys, numpy as np
from PIL import Image
OUT=os.path.abspath(os.path.join(os.path.dirname(__file__),'../assets/alley')); S=int(os.environ.get('SPP','64')); RES=int(os.environ.get('RES','2048'))
FT=.3048; IN=.0254; W=41.5*IN; L=60*FT; END=L+34.19*IN; GUT=9.25*IN; PITCH=W+2*GUT+.26; NL=5; X0,X1=-PITCH*2.5-.6,PITCH*2.5+.6; BACK=-7.5; H=3.7; APP=-4.72
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
srgb=lambda h:tuple((int(h[i:i+2],16)/255)**2.2 for i in(1,3,5))
V,F,C=[],[],[]              # room, vertex coloured
SV,SF,SU=[],[],[]           # glossy wood: uv = across boards, metres down-lane
GV,GF,GC=[],[],[]           # glowing panels
def quad(a,b,c,d,col):
    n=len(V); V.extend([a,b,c,d]); F.append((n,n+1,n+2,n+3)); C.append(srgb(col))
def grid(a,b,c,d,col,nu=1,nv=1):
    a,b,c,d=map(np.array,(a,b,c,d)); p=lambda s,t:tuple((a*(1-s)+b*s)*(1-t)+(d*(1-s)+c*s)*t)
    for i in range(nu):
        for j in range(nv): quad(p(i/nu,j/nv),p((i+1)/nu,j/nv),p((i+1)/nu,(j+1)/nv),p(i/nu,(j+1)/nv),col)
def box(x0,x1,y0,y1,z0,z1,col,top=None,skip=''):
    f={'z':((x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)),'b':((x0,y1,z0),(x1,y1,z0),(x1,y0,z0),(x0,y0,z0)),'f':((x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)),'k':((x1,y1,z0),(x0,y1,z0),(x0,y1,z1),(x1,y1,z1)),'l':((x0,y1,z0),(x0,y0,z0),(x0,y0,z1),(x0,y1,z1)),'r':((x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1))}
    for k,q in f.items():
        if k not in skip: quad(*q,top if k=='z' and top else col)
def wood(x0,x1,y0,y1,z,u0,u1):
    n=len(SV); SV.extend([(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)]); SF.append((n,n+1,n+2,n+3)); SU.append([(u0,y0),(u1,y0),(u1,y1),(u0,y1)])
def glow(a,b,c,d,col,e):
    n=len(GV); GV.extend([a,b,c,d]); GF.append((n,n+1,n+2,n+3)); GC.append((col,e))
def cyl(x,y,z0,z1,r0,r1,col,n=16):
    for i in range(n):
        a,b=i*2*math.pi/n,(i+1)*2*math.pi/n; quad((x+r0*math.cos(a),y+r0*math.sin(a),z0),(x+r0*math.cos(b),y+r0*math.sin(b),z0),(x+r1*math.cos(b),y+r1*math.sin(b),z1),(x+r1*math.cos(a),y+r1*math.sin(a),z1),col)
lanes=[(i-NL//2)*PITCH for i in range(NL)]
wood(X0,X1,APP,-.02,0,(X0+W/2)/W,(X1+W/2)/W)                         # approach
grid((X0,-.02,0),(X1,-.02,0),(X1,0,0),(X0,0,0),'#141414')            # foul line
for cx in lanes:
    wood(cx-W/2,cx+W/2,0,END,0,0,1)
    for s in(-1,1):                                                  # round gutters
        a=cx+s*W/2; pts=[(a+s*GUT*(1-math.cos(t))/2,-.088*math.sin(t)) for t in np.linspace(0,math.pi,8)]
        for (xa,za),(xb,zb) in zip(pts,pts[1:]):
            for j in range(10):
                q=[(xa,L*j/10*1.0,za),(xb,L*j/10,zb),(xb,L*(j+1)/10,zb),(xa,L*(j+1)/10,za)]; quad(*(q if s>0 else q[::-1]),'#767a82')
        g=[(a,L,-.09),(a+s*GUT,L,-.09),(a+s*GUT,END,-.09),(a,END,-.09)]; quad(*(g if s>0 else g[::-1]),'#5c5f66')
        k=cx+s*(W/2+GUT); q=[(k,L-.55,-.1),(k,END+.9,-.1),(k,END+.9,.95),(k,L-.55,.95)]; quad(*(q if s<0 else q[::-1]),'#a4a7ad')  # kickback
    grid((cx-W/2-GUT,END,-.22),(cx+W/2+GUT,END,-.22),(cx+W/2+GUT,END+.95,-.22),(cx-W/2-GUT,END+.95,-.22),'#1a1a1c')
    quad((cx-W/2,END,-.22),(cx-W/2,END,0),(cx+W/2,END,0),(cx+W/2,END,-.22),'#2a2019')
    grid((cx-W/2-GUT,END+.95,-.22),(cx+W/2+GUT,END+.95,-.22),(cx+W/2+GUT,END+.95,1.0),(cx-W/2-GUT,END+.95,1.0),'#151517')           # curtain
    glow((cx-W/2-.1,L-.38,.93),(cx+W/2+.1,L-.38,.93),(cx+W/2+.1,L-.18,.99),(cx-W/2-.1,L-.18,.99),(1,.97,.92),60)                    # pin light
for i in range(NL+1):                                                # caps between lanes
    c=(i-NL/2)*PITCH; box(c-.13,c+.13,0,L-.55,-.1,.012,'#4a4d55','#646871','b')
    box(c-.13,c+.13,L-.55,END+1,-.1,.98,'#6d7076',None,'bk')
box(X0,X1,L-.62,L-.5,.62,1.62,'#20242c',None,'k')                    # masking unit, front carries the art
box(X0,X1,L-.5,END+1,1.0,1.1,'#111214',None,'')
quad((X0,L-.5,1.6),(X1,L-.5,1.6),(X1,L-.5,H),(X0,L-.5,H),'#3a3f4a')
grid((X0,APP-3.2,-.002),(X1,APP-3.2,-.002),(X1,APP,-.002),(X0,APP,-.002),'#3b3f4a',4,3) # concourse carpet
for x,s in((X0,1),(X1,-1)):
    q=[(x,BACK-.6,0),(x,END,0),(x,END,1.05),(x,BACK-.6,1.05)]; quad(*(q if s>0 else q[::-1]),'#6a4a30')
    for j in range(9):
        y0,y1=BACK-.6+j*(END-BACK+.6)/9,BACK-.6+(j+1)*(END-BACK+.6)/9; q=[(x,y0,1.05),(x,y1,1.05),(x,y1,H),(x,y0,H)]; quad(*(q if s>0 else q[::-1]),'#a9b1ba')
        ym=(y0+y1)/2; xs=x+s*.06; box(min(x,xs),max(x,xs),ym-.09,ym+.09,1.75,2.15,'#c8c4ba')
        for z0,z1 in((2.16,2.22),(1.69,1.74)): glow((x+s*.005,ym-.07,z0),(x+s*.09,ym-.07,z0),(x+s*.09,ym+.07,z0),(x+s*.005,ym+.07,z0),(1,.76,.5),30)
quad((X1,BACK-.6,0),(X0,BACK-.6,0),(X0,BACK-.6,H),(X1,BACK-.6,H),'#7d2f2a')
# ceiling: stepped tiles sloping light rows between baffles
nb=9; y=BACK-.6; step=(L-.5-y)/nb
for j in range(nb):
    a,b=y+j*step,y+(j+1)*step; hz=H-.0; quad((X0,b,hz),(X1,b,hz),(X1,a,hz),(X0,a,hz),'#d9d7d0')
    box(X0,X1,b-.12,b,hz-.42,hz,'#c9c6bd',None,'zk'); quad((X1,b,hz-.42),(X0,b,hz-.42),(X0,b,hz),(X1,b,hz),'#e4e1d8')
    for cx in lanes:                                                  # hidden rows light the lanes from behind each baffle; panels over the approach
        e=(15 if b<1 else 7); glow((cx-.55,b-.55,hz-.01),(cx-.55,b-.25,hz-.01),(cx+.55,b-.25,hz-.01),(cx+.55,b-.55,hz-.01),(1,.9,.78),e)
glow((X0+.3,L-1.55,H-.44),(X0+.3,L-1.35,H-.50),(X1-.3,L-1.35,H-.50),(X1-.3,L-1.55,H-.44),(1,.93,.85),14)   # washes the masking unit
# ball return beside the player's lane
rx=PITCH/2; box(rx-.17,rx+.17,-3.05,-1.55,0,.42,'#33363d','#4a4e57','b'); box(rx-.25,rx+.25,-3.1,-1.5,.42,.50,'#4a4e57','#26282e')
for s in(-1,1): box(rx+s*.2-.018,rx+s*.2+.018,-3.05,-1.55,.50,.535,'#a9adb3','#c5c9cf','b')
box(rx-.2,rx+.2,-1.5,-1.12,0,.72,'#3b404a','#b3272d','b')
box(-rx-.17,-rx+.17,-3.05,-1.55,0,.42,'#33363d','#4a4e57','b'); box(-rx-.25,-rx+.25,-3.1,-1.5,.42,.50,'#4a4e57','#26282e')
for cx in lanes:                                                      # seating and score consoles
    for k in(-1,0,1):
        x=cx+k*.55; box(x-.23,x+.23,APP-1.5,APP-1.05,.38,.45,'#b3272d'); box(x-.23,x+.23,APP-1.58,APP-1.5,.45,.88,'#b3272d'); box(x-.03,x+.03,APP-1.35,APP-1.2,0,.38,'#55585e')
    cyl(cx,APP-2.35,0,.72,.05,.05,'#55585e'); box(cx-.4,cx+.4,APP-2.65,APP-2.05,.72,.76,'#6a4a30')
for cx in lanes: box(cx-.62,cx+.62,.55,.63,2.38,3.08,'#121317',None,''); box(cx-.02,cx+.02,.58,.62,3.08,H,'#2a2a2a',None,'zb')         # monitors
def make(name,v,f): 
    m=bpy.data.meshes.new(name); m.from_pydata(v,[],f); m.update(); o=bpy.data.objects.new(name,m); sc.collection.objects.link(o); return o
def mat(name,fn):
    m=bpy.data.materials.new(name); m.use_nodes=True; fn(m,m.node_tree,m.node_tree.nodes['Principled BSDF']); return m
room=make('room',V,F); ca=room.data.color_attributes.new('Col','FLOAT_COLOR','CORNER')
ca.data.foreach_set('color',np.repeat(np.c_[np.array(C),np.ones(len(C))],4,axis=0).ravel().astype('f4'))
def rm(m,t,b): a=t.nodes.new('ShaderNodeVertexColor'); a.layer_name='Col'; t.links.new(a.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.7; m.use_backface_culling=False
room.data.materials.append(mat('room',rm))
wd=make('wood',SV,SF); wd.data.uv_layers.new(name='UVMap').data.foreach_set('uv',np.array(SU,'f4').ravel())
def wm(m,t,b): b.inputs['Base Color'].default_value=(*srgb('#c08d54'),1); b.inputs['Roughness'].default_value=.16
wd.data.materials.append(mat('wood',wm))
cols=sorted(set(GC)); gl=make('glow',GV,GF)
for col,e in cols:
    def gm(m,t,b): b.inputs['Emission Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=e; b.inputs['Base Color'].default_value=(0,0,0,1)
    gl.data.materials.append(mat(f'glow_{len(gl.data.materials)}',gm))
gl.data.polygons.foreach_set('material_index',[cols.index(c) for c in GC])
print('faces',len(F),len(SF),len(GF))
# second UV set for the light atlas
for o,mg in((room,.0015),(wd,.004)):
    while len(o.data.uv_layers)<1: o.data.uv_layers.new(name='UVMap')
    o.data.uv_layers.new(name='Light'); o.data.uv_layers.active_index=1
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
    if o is wd:                                                        # hand layout: long strips side by side
        uv=o.data.uv_layers['Light'].data; n=len(SF)
        for p in o.data.polygons:
            i=p.index; a,b=((.01,.30) if i==0 else (.32+(i-1)*.135,.32+(i-1)*.135+.115))
            for li,(u,v) in zip(p.loop_indices,((a,.01),(b,.01),(b,.99),(a,.99))): uv[li].uv=(u,v)
    else:
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=.6,island_margin=mg,scale_to_bounds=False,area_weight=0.); bpy.ops.object.mode_set(mode='OBJECT')
r=sc.render; r.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=S; cy.max_bounces=8; cy.use_denoising=False; cy.sample_clamp_indirect=6
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0,0,0,1)
def denoise(a):                                                        # Intel OIDN in lightmap mode: pip install pyoidn
    import pyoidn
    return np.asarray(pyoidn.denoise(np.ascontiguousarray(a,'f4'),hdr=True,filter_type='RTLightmap'))
def bake(o,res):
    im=bpy.data.images.new(o.name+'_l',res,res,float_buffer=True); im.colorspace_settings.name='Non-Color'
    for m in o.data.materials: n=m.node_tree.nodes.new('ShaderNodeTexImage'); n.image=im; m.node_tree.nodes.active=n
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; o.data.uv_layers.active_index=1
    bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},margin=6,use_clear=True)
    a=np.empty(res*res*4,'f4'); im.pixels.foreach_get(a); a=a.reshape(res,res,4)[::-1,:,:3]; a=denoise(a); print(o.name,'light mean',a.mean(),'p99',np.percentile(a,99))
    Image.fromarray((np.clip(np.sqrt(a/4),0,1)*255+.5).astype('u1')).save(f'{OUT}/{o.name}_light.png')   # shader decodes x*x*4
os.makedirs(OUT,exist_ok=True)
if 'nobake' not in sys.argv: bake(room,RES); bake(wd,RES)
# reflection panorama seen from the approach, used by balls and pins
cam=bpy.data.cameras.new('p'); cam.type='PANO'; cam.panorama_type='EQUIRECTANGULAR'; co=bpy.data.objects.new('p',cam); sc.collection.objects.link(co); co.location=(0,-1.2,.9); co.rotation_euler=(math.pi/2,0,0); sc.camera=co
cy.use_denoising=True; cy.samples=S; r.resolution_x,r.resolution_y=1024,512; r.image_settings.file_format='HDR'; r.filepath=OUT+'/pano.hdr'; bpy.ops.render.render(write_still=True)
if 'preview' in sys.argv:
    cam.type='PERSP'; cam.lens=20; co.location=(0,-3.4,1.6); co.rotation_euler=(math.radians(84),0,0); r.image_settings.file_format='JPEG'; sc.view_settings.view_transform='AgX'; r.resolution_x,r.resolution_y=1280,720; r.filepath='/tmp/alley_preview.jpg'; bpy.ops.render.render(write_still=True)
bpy.ops.object.select_all(action='DESELECT')
for o in(room,wd,gl): o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT+'/alley.glb',use_selection=True,export_format='GLB',export_vertex_color='ACTIVE',export_materials='EXPORT',export_tangents=False)
