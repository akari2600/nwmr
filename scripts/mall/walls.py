"""Build the independent, editable wall study. Blender background / factory startup."""
import bpy as b,math,sys,os,json
from mathutils import Vector as V
from pathlib import Path
P=Path(__file__).resolve().parent
ROOT=P.parents[1]
SURVEY=ROOT/'plans'/'survey'
OUT=ROOT/'exports'
sys.path.insert(0,str(P))
from layout import schedule,controls,units,edges
from collections import Counter
s=b.context.scene
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.name='Walls   /   Northwest Mall'
s.unit_settings.system='IMPERIAL'
s.unit_settings.length_unit='FEET'
s.unit_settings.scale_length=.3048
s['Ground']='1 BU = 1 foot. (+X) Foley’s. (+Y) food court. Z = 0 at finished mall floor.'
s['Source']='Northwest-Walls.svg and Northwest-Units.svg. Every object with W number links to plans/survey/walls.csv.'
def col(name,parent=None):
 c=b.data.collections.new(name);(parent or s.collection).children.link(c);return c
model=col('G    PLAN    /    Walls in survey feet')
partition=col('01    Shared demising walls',model)
back=col('02    Service & back walls',model)
returns=col('03    Returns & passages',model)
outer=col('04    Perimeter & anchor seams',model)
front=col('05    Storefront openings',model)
infill=col('06    Removable shop glazing',model)
floors=col('07    Unit floor plates',model)
base=col('08    Common floor',model)
ref=col('09    Non-wall lines   /   hidden',model)
view=col('Wall study   /   cameras & light')
def color(h):
 v=[int(h[i:i+2],16)/255 for i in (0,2,4)]
 return [q/12.92 if q<=.04045 else ((q+.055)/1.055)**2.4 for q in v]+[1]
def mat(n,h,rough=.78):
 m=b.data.materials.new('Plan   /   '+n)
 m.diffuse_color=color(h);m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=m.diffuse_color;bs.inputs['Roughness'].default_value=rough
 return m
paint=mat('Tenant partitions','e6ded0')
face=mat('Lease face','f6edda')
solid=mat('Service finish','d0ccc1')
frame=mat('Window metal','597173',.36)
glass=mat('Glazing proxy','79a3a4',.18)
bs=glass.node_tree.nodes.get('Principled BSDF')
bs.inputs['Transmission Weight'].default_value=.67
bs.inputs['IOR'].default_value=1.43
glass.diffuse_color=(*glass.diffuse_color[:3],.45)
cap=mat('Section edge','334b52')
ledge=mat('Entry trim','994b32')
sign=mat('Portal trim','166b6d')
slab=mat('Plaza floor','ecdfc7')
unitm=[mat('Unit shell '+str(i),v) for i,v in enumerate(('c4cdc6','c3d1cf','c8d4ce','c6cfc9','d0d8d2'))]
outline=mat('Outline','58686a')
def mesh(c,name,verts,faces,mats=(),indices=None):
 me=b.data.meshes.new(name)
 me.from_pydata(verts,[],faces)
 for m in mats:me.materials.append(m)
 if indices:me.polygons.foreach_set('material_index',indices)
 me.update()
 o=b.data.objects.new(name,me)
 c.objects.link(o)
 return o
def slabobj(c,n,points,m,top=0,thick=.1):
 # The local winding of the original lease curves varies between insets.
 area=sum(x*Y-X*y for (x,y),(X,Y) in zip(points,points[1:]+points[:1]))
 if area<0:points=list(reversed(points))
 k=len(points)
 verts=[(x,y,z) for z in [top-thick,top] for x,y in points]
 faces=[list(reversed(range(k))),list(range(k,k*2))]+[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)]
 return mesh(c,n,verts,faces,[m])
class Edge:
 def __init__(self,r):
  self.r=r;self.a=V((r['x1'],r['y1'],0));self.b=V((r['x2'],r['y2'],0));self.L=(self.a-self.b).length
  self.v=[];self.f=[];self.m=[];self.idx=[]
 def box(self,i,j,d,lo,hi,m,topmat=None,off=0.):
  assert i<j and lo<hi and d>0
  start=len(self.v)
  self.v.extend((x,y,z) for z in (lo,hi) for x,y in ((i,off-d/2),(j,off-d/2),(j,off+d/2),(i,off+d/2)))
  for f in [(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]:
   ma=topmat if topmat and f[0]==4 else m
   if ma not in self.m:self.m.append(ma)
   self.f.append(tuple(start+n for n in f));self.idx.append(self.m.index(ma))
 def save(self,c,role):
  r=self.r
  label=r['units'] or r['source'][5:]
  n=f"W{r['no']:03}   |   {role}   |   {label}"
  o=mesh(c,n,self.v,self.f,self.m,self.idx)
  o.location=self.a;o.rotation_euler.z=math.atan2(self.b.y-self.a.y,self.b.x-self.a.x)
  for k,v in r.items():o['Plan '+k]=v
  o['Source']='Northwest-Walls.svg'
  o['Interpretation']=role
  return o
def segment(r):
 k=r['kind'];z=r['zone']
 e=Edge(r);L=e.L
 if k in ['Reference','Opening']:
  me=b.data.meshes.new('Reference')
  me.from_pydata([e.a,e.b],[(0,1)],[])
  o=b.data.objects.new(f"W{r['no']:03}   |   {z}    /    {r['source']}",me)
  ref.objects.link(o)
  o.hide_render=True
  for a,v in r.items():o['Plan '+a]=v
  return
 if k=='Front' and L>4:
  # Open between jambs. Neutral removable infill is separate from the structural blocks.
  e.box(0,L,.57,10.375,12,face,ledge if z in ('B','C') else sign)
  e.box(0,L,.63,10.31,10.4,frame)
  for pos in [0,L-.32]:e.box(pos,pos+.32,.5,0,10.375,face)
  e.save(front,'Header')
  q=Edge(r);q.box(.32,L-.32,.078,.19,10.31,glass)
  q.box(.32,L-.32,.22,0,.19,frame)
  n=max(1,round(L/5.))
  for j in range(1,n):
   x=L*j/n
   q.box(x-.045,x+.045,.18,.19,10.31,frame)
  q.save(infill,'Glazing proxy')
 else:
  inside=k=='Partition'
  normal=z=='Shared'
  per=k in ('Boundary','Seam')
  c=partition if normal else back if inside else outer if per else returns
  material=paint if normal else solid if per or inside else face
  width=.5 if inside or per else .42
  # Local X always coincides with the traced centerline, even for chamfers.
  e.box(0,L,width,0,12,material,cap if k!='Return' else (ledge if z in ('B','C') else sign))
  e.box(0,L,width+.038,.01,.34,outline)
  e.save(c,k+' / '+z)
rows=schedule()
for r in rows:segment(r)
for i,(name,ps) in enumerate(units.items()):
 if name.startswith('K-'):continue
 ob=slabobj(floors,'Floor   /   '+name,ps,unitm[i%5],0,.095)
 ob['SVG']='Unit-'+name;ob['Source']='Northwest-Units.svg'
# Continuous common subfloor. Returns and transitions follow the south SVG coordinates.
outline_xy=[(-400.75,-178.125),(-239.375,-178.125),(-239.375,-161.04501),(-119.5,-161.04501),(-119.5,-178.125),(250.75,-178.125),(250.75,-183.5),(270.25,-183.5),(270.25,-179.125),(400.75,-179.125),(400.75,160.5),(390.5,160.5),(390.5,281.875),(159.875,281.875),(159.875,260.75),(40.125,260.75),(40.125,240),(-39.25,240),(-39.25,261.125),(-379.75,261.125),(-379.75,180.375),(-400.75,180.375)]
slabobj(base,'Gallery subfloor   /   plan envelope',outline_xy,slab,-.018,.3)
ref.hide_render=True
b.context.view_layer.layer_collection.children[model.name].children[ref.name].hide_viewport=True
# Static axonometric and vertical views. No timeline selections.
def camera(n,p,target,scale):
 data=b.data.cameras.new(n);data.type='ORTHO';data.ortho_scale=scale;data.clip_end=5000;data.clip_start=.1
 o=b.data.objects.new(n,data);view.objects.link(o)
 o.location=p;o.rotation_euler=(V(target)-V(p)).to_track_quat('-Z','Y').to_euler()
 return o
ax=camera('Walls   /   oblique',(129,-604,1020),(0,49,3.5),937)
pl=camera('Walls   /   overhead',(0,49,1200),(0,49,0),862)
s.camera=ax
world=b.data.worlds.new('Gallery   /   white sweep');s.world=world;world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.81,.89,1,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.76
d=b.data.lights.new('Study light','SUN');d.energy=2.8;d.angle=.16;d.color=(1,.91,.79)
sun=b.data.objects.new('Study light',d);view.objects.link(sun);sun.rotation_euler=(.47,-.36,-.14)
s.render.engine='CYCLES';s.cycles.samples=10;s.cycles.use_denoising=True
s.cycles.max_bounces=4;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.render.film_transparent=False
s.render.resolution_x=2400;s.render.resolution_y=1540;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.filepath='//stills/Walls.png'
for screen in b.data.screens:
 for ar in screen.areas:
  if ar.type!='VIEW_3D':continue
  sp=ar.spaces.active;sp.overlay.show_overlays=False;sp.clip_start=.1;sp.clip_end=5000
  sp.shading.type='SOLID';sp.shading.color_type='MATERIAL';sp.shading.light='STUDIO'
  sp.shading.show_cavity=True;sp.shading.cavity_type='BOTH';sp.shading.show_shadows=True
  rv=sp.region_3d;rv.view_location=(0,49,2);rv.view_rotation=ax.rotation_euler.to_quaternion()
  rv.view_distance=866;rv.view_perspective='ORTHO'
b.context.view_layer.update()
b.context.preferences.filepaths.save_version=0
for f in [ROOT/'docs'/'walls.md',OUT/'walls.csv']:
 if f.exists():b.data.texts.load(str(f),internal=True)
print('Plan wall parts',len(rows),Counter(o.name.split('   |   ')[1] for o in model.all_objects if o.name.startswith('W')))
b.ops.wm.save_as_mainfile(filepath=str(OUT/'Walls.blend'),compress=True)
if '--still' in sys.argv:
 for cam,key in [(ax,'Walls'),(pl,'Overhead')]:
  s.camera=cam;s.render.filepath=str(OUT/(key+'.png'))
  b.ops.render.render(write_still=True)
