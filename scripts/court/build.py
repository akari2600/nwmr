"""Northwest Mall | The last hour, center court. Blender 5.3, units in feet.
Open the exterior master in a new background process. A new project is saved separately.
"""
import bpy as b, math, sys, json, random, os
from math import sin,cos,pi,radians as rad
from mathutils import Vector as V, Matrix
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
ROOT=P.parents[1]
SURVEY=ROOT/'plans'/'survey'
OUT=ROOT/'exports'
base=OUT/'Exterior.blend'
if Path(b.data.filepath)!=base:b.ops.wm.open_mainfile(filepath=str(base))
S=b.context.scene
S.name='Northwest Mall  |  Center court'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
draft='draft' in args
cfg=json.loads((SURVEY/'court.json').read_text())
random.seed(390)
def col(n,parent=None):
 c=b.data.collections.new(n)
 (parent or S.collection).children.link(c);return c
def coll(prefix):return next(c for c in S.collection.children if c.name.startswith(prefix))
source=col('B    SURROUNDINGS    /    Exterior study')
C=col('A    CENTER COURT    /    Final Hour')
court=coll('07 ')
for c in list(S.collection.children):
 if c not in [source,C]:
  S.collection.children.unlink(c)
  (C if c==court else source).children.link(c)
def sub(name):return col(name,C)
deck=sub('01    Limestone & circulation')
shell=sub('02    Ceiling, cove & perimeter')
columns=sub('03    Columns & sconces')
stage=sub('04    Platform, basins & railings')
furn=sub('05    Dining tables & chairs')
truss=sub('06    Trusses, stage lighting & services')
court.name='07    Skylight  /  40 × 40 ft, revised elevation'
north=sub('08    Food court & counters')
south=sub('09    Palais Royal')
mall=sub('10    West & east concourses')
cart=sub('11    Kiosks, planting & fixtures')
light=sub('12    Interior lighting')
cams=col('C    CAMERAS    /    9 frame matches & guided views')
point=col('D    SURVEY    /    camera path')
def get(prefix):return next(o for o in S.objects if o.name.startswith(prefix))
def material(prefix):return next(m for m in b.data.materials if m.name.startswith(prefix))
def drop(ob):b.data.objects.remove(ob,do_unlink=True)

def rgb(h):
 return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)
def mat(name,h,metal=0,rough=.65,pattern=None):
 m=b.data.materials.new(name);m.diffuse_color=rgb(h);m.use_nodes=True
 nt=m.node_tree;nd=nt.nodes;link=nt.links.new;bs=nd.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=rgb(h);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
 if pattern:
  h2,size=pattern;tc=nd.new('ShaderNodeTexCoord');tc.location=(-850,100)
  n=nd.new('ShaderNodeTexNoise');n.location=(-620,100);n.inputs['Scale'].default_value=size;n.inputs['Detail'].default_value=5
  link(tc.outputs['Object'],n.inputs['Vector'])
  ramp=nd.new('ShaderNodeValToRGB');ramp.location=(-370,110)
  for el,co,pos in zip(ramp.color_ramp.elements,[h,h2],[.26,.74]):el.color=rgb(co);el.position=pos
  link(n.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],bs.inputs[0])
 return m
def group(c,name,pos=(0,0,0),angle=0):
 o=b.data.objects.new(name,None);c.objects.link(o);o.location=pos;o.rotation_euler.z=rad(angle);o.empty_display_size=1;return o
class Mesh:
 def __init__(self,c,n,parent=None):
  self.c=c;self.n=n;self.p=parent;self.v=[];self.f=[];self.m=[];self.idx=[]
 def poly(self,m,points,faces=None):
  if m not in self.m:self.m.append(m)
  i=len(self.v);self.v.extend(points)
  for f in (faces if faces!=None else [range(len(points))]):
   self.f.append(tuple(j+i for j in f));self.idx.append(self.m.index(m))
 def emit(self,bevel=0):
  me=b.data.meshes.new(self.n);me.from_pydata(self.v,[],self.f)
  for m in self.m:me.materials.append(m)
  me.polygons.foreach_set('material_index',self.idx)
  me.update()
  o=b.data.objects.new(self.n,me);self.c.objects.link(o)
  if self.p:o.parent=self.p
  if bevel:
   mod=o.modifiers.new('Eased edges','BEVEL');mod.width=bevel;mod.segments=2;mod.limit_method='ANGLE'
  return o
 def prism(self,m,pts,delta):
  n=len(pts);d=V(delta);pts=list(map(V,pts))
  if (pts[1]-pts[0]).cross(pts[2]-pts[1]).dot(d)<0:pts.reverse()
  self.poly(m,pts+[p+d for p in pts],[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])
 def box(self,m,x,y,z,a,b,h):
  self.prism(m,[(x-a/2,y-b/2,z-h/2),(x+a/2,y-b/2,z-h/2),(x+a/2,y+b/2,z-h/2),(x-a/2,y+b/2,z-h/2)],(0,0,h))
 def rect(self,m,x0,x1,y0,y1,z0,z1):
  self.box(m,(x0+x1)/2,(y0+y1)/2,(z0+z1)/2,abs(x1-x0),abs(y1-y0),abs(z1-z0))
 def bar(self,m,p,q,w,d=None,axis=(0,0,1)):
  p,q=V(p),V(q);v=(q-p).normalized();u=v.cross(V(axis))
  if u.length<.001:u=v.cross(V((1,0,0)))
  u.normalize();t=v.cross(u)*(d or w)/2;u*=w/2
  self.prism(m,[p-u-t,p+u-t,p+u+t,p-u+t],q-p)
 def cyl(self,m,p,q,r,n=16):
  p,q=V(p),V(q);v=(q-p).normalized();u=v.orthogonal().normalized();w=v.cross(u)
  self.prism(m,[p+r*(cos(2*pi*j/n)*u+sin(2*pi*j/n)*w) for j in range(n)],q-p)
def ring(o,m,x,y,z,a,d,h,w):
 for s in [-1,1]:
  o.box(m,x+s*(a-w)/2,y,z,w,d,h);o.box(m,x,y+s*(d-w)/2,z,a-2*w,w,h)


def roof(o,mat,x0,x1,y0,y1,h,holes=(),th=.55):
 xx=sorted(set([x0,x1]+[q for hole in holes for q in hole[:2]]))
 for l,r in zip(xx,xx[1:]):
  last=y0
  for a,d,m,n in sorted(holes,key=lambda h:h[2]):
   if l>=a and r<=d:
    if m>last:o.rect(mat,l,r,last,m,h-th,h)
    last=n
  if last<y1:o.rect(mat,l,r,last,y1,h-th,h)

def glow(n,h,power=1):
 m=mat(n,h,rough=.37)
 bs=m.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Emission Color'].default_value=rgb(h)
 bs.inputs['Emission Strength'].default_value=power
 return m
def tint(m,h,power):
 bs=m.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Emission Color'].default_value=rgb(h)
 bs.inputs['Emission Strength'].default_value=power
def link(c,name,d,p,pr=None):
 ob=b.data.objects.new(name,d);c.objects.link(ob);ob.parent=pr;ob.location=p;return ob
def lamp(name,p,watts,d=1,color=(1,.81,.63),target=None,rect=None,spot=None):
 if 'unlit' in args:return
 l=b.data.lights.new(name,'SPOT' if spot else 'AREA' if target else 'POINT')
 l.energy=watts;l.color=color
 if target and not spot:
  l.shape='DISK';l.size=d
  if rect:l.shape='RECTANGLE';l.size_y=rect
  if hasattr(l,'spread'):l.spread=rad(145)
 else:
  l.shadow_soft_size=d
  if spot:l.spot_size=rad(spot);l.spot_blend=.68
 o=link(light,name,l,p)
 if any(w in name for w in ['diffused','reflected','bounce','wash','halo','Gallery','Cove strip']):o.visible_glossy=False
 if target:o.rotation_euler=(V(target)-V(p)).to_track_quat('-Z','Y').to_euler()
 return o
def tube(o,m,p,q,r=.03,n=8):o.cyl(m,p,q,r,n)
def path(o,m,ps,r=.03,n=8):
 for p,q in zip(ps,ps[1:]):o.cyl(m,p,q,r,n)
def lathe(o,m,x,y,sections,n=24):
 def pts(z,r):return [(x+r*cos(2*pi*i/n),y+r*sin(2*pi*i/n),z) for i in range(n)]
 rings=[pts(z,max(r,.001)) for z,r in sections]
 faces=[(i,j,j+n,i+n) for i in range(n) for j in [(i+1)%n]]
 for a,d in zip(rings,rings[1:]):o.poly(m,a+d,faces)
def tile(o,m,x,y,z,w,d):o.poly(m,[(x-w/2,y-d/2,z),(x+w/2,y-d/2,z),(x+w/2,y+d/2,z),(x-w/2,y+d/2,z)])
# Local fonts supply outlines only. Blender text is baked to meshes before saving.
fonts={}
def label(c,s,p,w,h,m,font='Arial Bold',ang=0,dep=.033,pr=None,spacing=1):
 d=b.data.curves.new('Legend','FONT')
 file=Path('/System/Library/Fonts/Supplemental')/(font+'.ttf')
 if file.exists():
  if font not in fonts:fonts[font]=b.data.fonts.load(str(file))
  d.font=fonts[font]
 d.body=s;d.space_character=spacing
 d.align_x='CENTER';d.align_y='CENTER';d.extrude=dep;d.resolution_u=5
 d.materials.append(m)
 ob=link(c,s,d,p,pr)
 b.context.view_layer.update()
 xx,yy,_=ob.dimensions
 ob.scale=(w/max(.01,xx),h/max(.01,yy),1)
 ob.rotation_euler=(pi/2,0,rad(ang))
 return ob
def bake_letters():
 dg=b.context.evaluated_depsgraph_get()
 for ob in list(C.all_objects):
  if ob.type!='FONT':continue
  d=b.data.meshes.new_from_object(ob.evaluated_get(dg));d.name=ob.name
  n=b.data.objects.new(ob.name,d);ob.users_collection[0].objects.link(n);n.parent=ob.parent;n.matrix_local=ob.matrix_local
  drop(ob)
 for cu in list(b.data.curves):
  if cu.users==0:b.data.curves.remove(cu)
 for font in fonts.values():
  if font.users==0:b.data.fonts.remove(font)
# The two vaults retain the original shared clear glazing shader.
glass=material('GLASS')
slate=mat('Court   /   patinated gray-green steel','87938c',.27,.37)
alloy=mat('Court   /   aluminum','a8aaa4',.5,.34)
iron=mat('Court   /   black metal','242326',.48,.29)
rope=mat('Court   /   black barrier belts','16151a',rough=.85)
white=mat('Court   /   eggshell','e7e0d4',rough=.6)
plaster=mat('Court   /   warm ceiling','ece4d6',rough=.82,pattern=('e6dfd4',1.4))
plaster2=mat('Court   /   lower cornice','cabca7',rough=.65)
pillar=mat('Court   /   warm column wrap','ebdfca',rough=.42)
shadow=mat('Court   /   reveals','635448',rough=.47)
jade=mat('Court   /   celadon bands','618585',.09,.35)
jade2=mat('Court   /   deep teal','1e5153',.05,.34)
brass=mat('Court   /   satin brass','be925d',.64,.29)
bronze=mat('Court   /   hammered copper','a6563a',.49,.32)
brown=mat('Court   /   umber rail','38252a',.21,.36)
black=mat('Court   /   espresso','19191b',.1,.36)
back=mat('Court   /   unlit shop','151621')
ceramic=mat('Court   /   ivory glazed tile','ece3ca',rough=.23)
grout=mat('Court   /   sanded joints','998873',rough=.74)
rubine=mat('Court   /   cabernet tile','862831',.05,.23)
salmon=mat('Court   /   persimmon','dd674d',.08,.37)
mauve=mat('Court   /   lilac enamel','97788d',.04,.25)
gold=mat('Court   /   ochre tile','d79355',.1,.38)
pearl=mat('Court   /   fascia','f6eedd',rough=.38)
wood=mat('Court   /   satin maple','bd8853',rough=.31,pattern=('dda774',.95))
edge=mat('Court   /   white oak edging','edc492',rough=.37,pattern=('c38a51',2.2))
seat=[mat('Seat   /   '+n,h,rough=.33) for n,h in [('Brick','ac5541'),('Sage','65816e'),('Umber','815740')]]
table=mat('Table   /   speckled laminate','e0c497',rough=.17,pattern=('ecdcc4',11))
carpet=mat('Stage   /   heathered mauve','a2939c',rough=.92,pattern=('b1a2a9',17))
onyx=mat('Stage   /   dark stepped tile','211e21',rough=.24,pattern=('382e30',4))
trim=mat('Stage   /   polished edge','544143',.55,.22)
leaf=[mat('Planting   /   '+str(i),h,rough=.47) for i,h in enumerate(('39653c','2e4c31','75924e','526f33','23432d','819e52'))]
loam=mat('Stage   /   topsoil','38281f',rough=.91,pattern=('716052',7))
concrete=mat('Basin   /   polished cast stone','b69d80',rough=.38,pattern=('d2bfa6',3))
cove=glow('Court   /   fluorescent cove','fff4e5',3.45)
opal=glow('Court   /   milk glass','fff4db',7.5)
lampmat=glow('Court   /   recessed lights','ffe0af',9.5)
stagebulb=glow('Court   /   stage lamps','fff3ed',32)
bulb=glow('Court   /   incandescent bulbs','ffce8f',9.5)
sign=glow('Court   /   lit lettering','fff8e7',1.36)
aqua=glow('Court   /   window blue','4ac0d3',.65)
metalgrid=mat('Court   /   shop gate','67635c',.38,.45)
darkpane=glass.copy();darkpane.name='Court   /   shop windows'
for node in darkpane.node_tree.nodes:
 if node.type=='BSDF_TRANSPARENT':node.inputs[0].default_value=(.75,.8,.79,1)
# Remove only the simplified court light well from the exterior study.
drop(next(o for o in court.objects if o.name.startswith('08 |')))
root=next(o for o in court.objects if o.type=='EMPTY')
root.location.z=25.30
root['Glass base ft']=25.75;root['New crown ft']=45.75
root['Reference']='Final Hour • 04:43–04:54 and earlier drone study'
up=get('Court lantern')
for v in up.data.vertices:
 v.co.z=20+(v.co.z-20)*(5.3/8)
up.data.update()
# Cut the full court through the former lower roof. Reuse untouched outer pieces.
old=get('Lower deck')
roofmat=old.data.materials[0]
new=Mesh(old.users_collection[0],'Lower deck • revised court cut')
roof(new,roofmat,-401,401,-161,161,20,[(-40,40,-25,55),(242,378,-8,6)])
for a,d,m,n in [(-401,-239,-178,-161),(-121,401,-178,-161),(-401,-380,161,181),(-380,391,161,240),(-380,-40,240,260),(40,391,240,260),(160,391,260,281)]:
 roof(new,roofmat,a,d,m,n,20)
new.emit();drop(old)
# Retain the original roof and exterior cameras in the surrounding model.
get('Sun').hide_render=True
get('Sun').hide_viewport=True
S.world.node_tree.nodes.get('Background').inputs[1].default_value=.008
S['Status']='Final Hour interior hypothesis • camera-matched. See docs/court.md.'
S['Height test']='Same 40 × 40 ft opening, glass spring 25.75 ft. 04:50 held out for rib geometry.'
# Floor stone, broken joints and inset bronze keys.
slab=Mesh(deck,'Polished limestone • staggered field')
stone=[mat('Court   /   limestone %02d'%i,h,rough=.185+(.015*(i%3)),pattern=(v,.79)) for i,(h,v) in enumerate([
 ('d0b696','ead8b9'),('d6bd9c','edddc1'),('dfc9a6','cbb08e'),('ccb596','e4cfb5'),('e7d0b0','dfc29e'),('d6b995','efdec9')])]
inlay=mat('Court   /   brown floor inlay','785747',rough=.27,pattern=('a9846e',1.5))
slab.rect(grout,-162,178,-36,145,-.055,-.012)
for i in range(-108,119):
 for j in (range(-26,142) if -27<=i<27 else range(-17,47)):
  x=(i+.5)*1.5;y=j+.5+(i%2)*.5
  if y>56 and abs(x)>23:continue
  tile(slab,random.choice(stone),x,y,0,1.487,.987)
slab.emit()
band=Mesh(deck,'Stone keys, perimeter lines & access cover')
for x in range(-132,139,6):
 for y in range(-21,54,6):
  tile(band,inlay,x,y,.005,.38,.38)
for x in [-121,-80,-39,39,80,120]:
 for dx in [-.16,.16]:tile(band,inlay,x+dx,15,.007,.12,61)
for y in [-23,52,80,115]:
 for dy in [-.15,.15]:tile(band,inlay,0,y+dy,.009,80,.13)
ring(band,bronze,-34.2,20.8,.019,3.7,3.65,.023,.038)
band.emit()


# Raised ceiling. The luminous reveal is set behind the lower lip of the cove.
ceil=Mesh(shell,'Coﬀer • raised white field and light slot')
roof(ceil,plaster,-37.05,37.05,-22.05,52.05,21.13,[(-21.35,21.35,-6.35,36.35)],.38)
ring(ceil,plaster,0,15,21.19,79.2,79.2,.45,2.7)
ring(ceil,plaster,0,15,19.15,79.6,79.6,4,.62)
ring(ceil,plaster,0,15,18.35,79,79,2.7,1.)
ring(ceil,cove,0,15,19.72,77.06,77.06,1.56,.28)
ring(ceil,cove,0,15,20.89,76.9,76.9,.11,1.46)
ring(ceil,plaster2,0,15,16.95,79.9,79.9,.24,1.42)
ring(ceil,plaster,0,15,17.2,79.2,79.2,.19,1.41)
ring(ceil,plaster2,0,15,16.72,79.5,79.5,.12,1.16)
ring(ceil,plaster,0,15,22.65,43.34,43.34,3.81,.27)
ring(ceil,shadow,0,15,24.72,43.33,43.33,.5,.33)
ring(ceil,plaster2,0,15,25.18,43.42,43.42,.64,1.69)
ring(ceil,brown,0,15,25.53,40.59,40.59,.26,.46)
ring(ceil,alloy,0,15,25.68,40.36,40.36,.13,.42)
ceil.emit()
lights=Mesh(shell,'Recessed cans • return grilles & pendants')
for i in range(4):
 a=i*pi/2
 def at(u,v,z):return (u*cos(a)-v*sin(a),15+u*sin(a)+v*cos(a),z)
 def boxm(o,m,u,v,z,w,d,h):o.box(m,*at(u,v,z),*( (w,d,h) if i%2==0 else (d,w,h)))
 # narrow wall-wash along the recessed cove
 lamp('Cove strip',at(0,37.8,19.75),580,72,(1,.9,.7),at(0,25,13),1.05)
 for u in range(-28,29,14):
  x,y,z=at(u,29,20.75)
  for m,r,h in [(white,.41,.03),(shadow,.34,.065),(lampmat,.27,.083)]:
   tube(lights,m,(x,y,z-h),(x,y,z-.001),r,20)
  if i%2==0 or abs(u)<28:lamp('Downlight',at(u,29,20.59),48,.52,(1,.79,.60),at(u,29,0))
 for u in [-25,-14,-5,5,14,25]:
  tube(lights,brass,at(u,23,20.75),at(u,23,20.58),.052)
  tube(lights,black,at(u,23,20.58),at(u,23,20.54),.08)
 for u in [-12.5,12.5]:
  boxm(lights,plaster2,u,32,20.719,1.5,1.15,.09)
  for j in range(8):boxm(lights,shadow,u-.58+j*.165,32,20.665,.075,.91,.034)
lights.emit()
# The open steel lattice sits above the column heads. All four sides have paired chords.
fr=Mesh(truss,'Box trusses • sixteen panels per side')
fix=Mesh(truss,'Theatrical spots • bodies, leads, yokes & lenses')
for i in range(4):
 a=i*pi/2
 def at(u,v,z):return V((u*cos(a)-v*sin(a),15+u*sin(a)+v*cos(a),z))
 for v in (19.63,20.16):
  for z in (20.89,24.74):
   fr.bar(slate,at(-20.15,v,z),at(20.15,v,z),.21,.27)
   fr.bar(alloy,at(-20.15,v,z-.14),at(20.15,v,z-.14),.24,.052)
  for j in range(17):
   u=-20+j*2.5
   fr.bar(slate,at(u,v,20.99),at(u,v,24.67),.125)
   if j<16:fr.bar(slate,at(u,v,21.02 if j%2 else 24.62),at(u+2.5,v,24.62 if j%2 else 21.02),.168)
 for j in range(17):
  u=-20+2.5*j
  for z in [20.88,24.72]:fr.bar(slate,at(u,19.59,z),at(u,20.23,z),.16)
 for v in (19.62,20.04):
  fr.bar(iron,at(-19.9,v,24.93),at(19.9,v,24.93),.078)
 for j,u in enumerate([-16.6,-14.7,-12.8,-8,-6,-2,0,3.9,7.55,11.3,13,15]):
  enabled=j in ([0,3,4,5,8,10] if i==3 else [0,3,7,10] if i in (0,2) else [2,5,9])
  p=at(u,19.32,24.52);t=at(u*.47,0 if i%2 else 4,.5)
  normal=(t-p).normalized()
  tube(fix,black,p-normal*.28,p+normal*.48,.24,16)
  tube(fix,iron,p-normal*.4,p-normal*.28,.205,12)
  tube(fix,iron,p+normal*.44,p+normal*.56,.265,20)
  tube(fix,stagebulb if enabled else shadow,p+normal*.553,p+normal*.575,.202,16)
  for signum in (-1,1):
   fix.bar(iron,at(u+signum*.27,19.34,24.45),at(u+signum*.27,19.73,24.84),.055)
  if j%2 or not enabled:
   path(fix,rope,[at(u+.16+sin(k*pi/14)*.30,19.52,24.67-1.17*sin(k*pi/14))+at(.48*k/14,0,0)-V((0,15,0)) for k in range(15)],.026,6)
  if enabled and j in [0,4,8,10]:lamp('Theater pool',p+normal*.68,410,.27,(1,.86,.81),t,spot=39)
fr.emit();fix.emit()
# The recorded grid has four wider arch ribs and a single infill panel.
detail=Mesh(truss,'Sister arches • inner fan mullions & single panel')
for y in (-5,2.5,10,20,27.5,35):
 def arc(j,r=19.66):return (r*cos(pi*j/14),y,25.75+r*sin(pi*j/14))
 for j in range(14):
  detail.bar(alloy,arc(j),arc(j+1),.42 if y in (-5,35) else .35,.31,(0,1,0))
  if y!=-5 and y!=35:detail.bar(white,arc(j,19.5),arc(j+1,19.5),.38,.09,(0,1,0))
for y in (-4.90,34.90):
 def end(k,j):return (2.5*k*cos(pi*j/14),y,25.75+2.5*k*sin(pi*j/14))
 for j in range(14):
  for i in range(1,8):detail.bar(alloy,end(i,j),end(i,j+1),.145,.215,(0,1,0))
  detail.bar(alloy,end(1,j),end(7.92,j),.18,.20,(0,1,0))
detail.prism(plaster2,[(19.6,15.09,25.88),(19.6,17.38,25.88),(19.11,17.38,29.75),(19.11,15.09,29.75)],(.07,0,0))
detail.emit()
# Thin looping suspended cable, traced across the glass in the 04:50 view
cab=Mesh(truss,'Suspension wires • inferred depth')
def cable(ps):
 for p,q in zip(ps,ps[1:]):
  v=V(p);w=V(q)
  path(cab,alloy,[v.lerp(w,i/15)-V((0,0,1.4*sin(pi*i/15))) for i in range(16)],.023,5)
cable([(19,34,25.1),(13,30,32),(5,23,37),(10,15,33),(5,9,37),(13,2,32),(19,-4,25.15)])
cable([(6,14,37),(4,14,40),(-7,17,40),(-14,18,37)])
cab.emit()
# The four bundled light columns
for x in (-20,20):
 for y in (-5,35):
  ob=Mesh(columns,('West' if x<0 else 'East')+'  /  '+('Palais' if y<0 else 'Food court'))
  ob.box(pillar,x,y,10.375,2,2,20.75)
  for z,h,w,m in [(.25,.5,2.06,plaster2),(2.88,.32,2.038,jade),(8.52,.35,2.04,jade),(17.9,.14,2.05,white),(20.65,.18,2.1,pillar)]:
   ob.box(m,x,y,z,w,w,h)
  for j in range(4):
   a=j*pi/2
   def pos(u,v,z):return V((x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z))
   ob.bar(bronze,pos(0,1.05,.57),pos(0,1.05,9.43),.106,.074)
   for h,r in [(1.52,.27),(7.22,.28)]:
    ob.prism(brass,[pos(-r,1.08,h),pos(0,1.08,h-r),pos(r,1.08,h),pos(0,1.08,h+r)],pos(0,.065,0)-V((x,y,0)))
   for side in (-1,1):
    ob.bar(bronze,pos(0,1.1,8.78),pos(side*.49,1.94,9.61),.084)
    ob.bar(bronze,pos(side*.49,1.94,9.61),pos(0,2.11,9.61),.086)
   ob.bar(bronze,pos(0,1.05,9.58),pos(0,2.14,9.58),.091)
   xx,yy,_=pos(0,2.07,0)
   lathe(ob,bronze,xx,yy,[(9.48,.11),(9.56,.29),(9.66,.36),(9.68,.42)],16)
   lathe(ob,opal if (x,y,j)!=(20,35,1) else white,xx,yy,[(9.66,.38),(9.8,.55),(10.22,.97),(10.28,.98),(10.3,.01)],12)
   lathe(ob,brass,xx,yy,[(10.225,.98),(10.257,.992)],12)
   lamp('Sconce',pos(0,1.95,10.7),33,.58,(1,.75,.46))
  ob.emit(.013)


# The stage fills the middle of a stepped fountain. Tops of the removable posts line up with both views.
o=Mesh(stage,'Low platform • carpet, deck and nosing')
o.rect(onyx,-11.48,11.48,-.1,30.1,0,2.76)
o.rect(carpet,-11.45,11.45,-.08,30.08,2.755,2.84)
for s in [-1,1]:
 o.box(black,11.49*s,15,2.71,.14,30.23,.26)
 for u in [-10.4,-5.2,0,5.2,10.4]:
  o.box(shadow,u,15+s*15.1,2.61,.057,.06,.34)
for y in [3,11,19,27]:
 o.box(alloy,7.87,y,2.846,.21,.14,.012)
o.emit(.033)
# Basins and shallow ribbed slopes, dark dry channels visible behind the floor belts.
for s in [-1,1]:
 o=Mesh(stage,('East' if s>0 else 'West')+' • dry channel, stepped stone apron and side returns')
 o.box(onyx,s*14.78,15,.037,6.8,30.6,.072)
 for j in range(14):
  h=2.63-.174*j
  x=11.54+j*.278
  o.box(onyx,s*x,15,h/2,.34,30.25,h)
  o.box(trim,s*(x+.116),15,h,.095,30.17,.025)
 o.box(inlay,s*17.96,15,.085,.2,30.54,.158)
 for sy in [-1,1]:
  y=15+sy*15.1
  o.box(concrete,s*14.7,y,1.36,6.66,.35,2.72)
  o.box(table,s*14.7,y,2.74,6.68,.39,.105)
 # Scattered pebbles in troughs.
 for j in range(160):
  x=s*random.uniform(15.54,17.73);y=random.uniform(.31,29.69)
  rr=random.uniform(.034,.122)
  o.cyl(random.choice((shadow,concrete,onyx,grout)),(x,y,.063),(x,y,.085+rr*.33),rr,6)
 o.emit(.012)
for s in [1,-1]:
 o=Mesh(stage,('North' if s==1 else 'South')+' • integrated planter and recessed ledge')
 y=15+s*16.7
 o.box(concrete,0,y,1.25,35.82,3.13,2.5)
 o.box(loam,0,y,2.55,35.64,2.83,.11)
 ring(o,table,0,y,2.66,35.92,3.31,.14,.27)
 o.emit(.04)
# Steps beside Palais Royal and central landing with black rectangular tubular handrails
o=Mesh(stage,'South • two short flights, landing & painted steel guard')
o.box(onyx,0,-4.83,1.4,8.38,3.7,2.8)
o.box(carpet,0,-4.83,2.801,8.38,3.7,.07)
o.rect(carpet,-4.2,4.2,-3.25,0,2.7,2.84)
for s in [-1,1]:
 for j in range(5):
  h=2.84*(5-j)/6;x=4.72+j*1.12
  o.box(black,s*x,-4.85,h/2,1.12,3.68,h)
  o.box(onyx,s*x,-4.85,h+.02,1.12,3.65,.057)
  o.box(trim,s*(x+.52),-4.85,h+.046,.075,3.65,.04)
 for y in [-6.61,-3.14]:
  for x,z in [(4.07,2.8),(9.38,.43)]:
   o.bar(iron,(s*x,y,z),(s*x,y,z+2.98),.109)
  for h in (1.35,2.98):
   o.bar(iron,(s*4.07,y,2.8+h),(s*9.48,y,.43+h),.102)
   if y<-6:o.bar(iron,(0,y,2.8+h),(s*4.07,y,2.8+h),.11)
 for x in [s*4.07]:
  for h in [4.14,5.78]:o.bar(iron,(x,-3.14,h),(x,.1,h),.117)
  o.bar(iron,(x,-.05,2.83),(x,-.05,5.8),.11)
o.bar(iron,(0,-6.61,2.8),(0,-6.61,5.82),.11)
o.emit(.018)
plants=Mesh(furn,'Planter grasses • arched two-tone blades')
def grass(x,y,z,h=1,n=32):
 for j in range(n):
  a=random.random()*2*pi
  r=random.uniform(.08,1.11)*h
  l=random.uniform(.6,1.34)*h
  start=V((x+.16*cos(a),y+.16*sin(a),z))
  vec=V((cos(a),sin(a),0));lat=V((-sin(a),cos(a),0))*random.uniform(.025,.068)*h
  m=random.choice(leaf);m2=random.choice(leaf[:4])
  def seg(t):
   ctr=start+vec*(r*t**1.35)+V((0,0,l*(1.58*t-.73*t*t)-r*t**4*.46))
   w=lat*(1.01-t*t)
   return ctr-w,ctr+vec*(.018*(1.01-t)),ctr+w
  last=seg(0)
  for k in range(1,7):
   curr=seg(k/6)
   for i in range(2):plants.poly(m if i==0 else m2,[last[i],last[i+1],curr[i+1],curr[i]])
   last=curr
for j in range(-11,12):
 for s in [-1,1]:
  if s<0 and abs(j)<4:continue
  for i in range(2):grass(j*1.49+random.uniform(-.22,.22),15+s*16.64+.49*(-1)**i,2.57,random.uniform(.95,1.72))
plants.emit()
# Retractable barriers on deck and on floor, matching the break and irregular spacing in Final Hour.
o=Mesh(stage,'Stanchions • upper deck and ground-level belts')
def belt(points,z,h,sag=.03):
 for x,y in points:
  lathe(o,iron,x,y,[(z,.63),(z+.04,.61),(z+.085,.41),(z+.126,.12),(z+.15,.073),(z+h-.15,.07),(z+h-.14,.105),(z+h+.11,.105),(z+h+.12,.01)],20)
 for p,q in zip(points,points[1:]):
  def at(t):return (p[0]*(1-t)+q[0]*t,p[1]*(1-t)+q[1]*t,z+h-.07-sag*4*t*(1-t))
  for j in range(8):o.bar(rope,at(j/8),at((j+1)/8),.036,.185)
belt([(-10.20,y) for y in (2.88,10.58,18.4,24,28.1)],2.84,3.02)
belt([(10.7,y) for y in (2.27,9.1,15.86,23.24,29.52)],2.84,3.02)
for s in [-1,1]:
 belt([(18.65*s,y) for y in [1,8,14.7,21.6,28.65]],0,3.01,.17)
o.emit()
# Service tables and hardwood chairs. One linked mesh per furniture component, independently moveable sets.
def rimrect(o,m,x,y,z,w,d,h,r=.14):
 pts=[]
 for (dx,dy),a in zip([(1,1),(-1,1),(-1,-1),(1,-1)],range(4)):
  for i in range(5):
   an=a*pi/2+i*pi/8
   pts.append((x+dx*(w/2-r)+r*cos(an),y+dy*(d/2-r)+r*sin(an),z))
 o.prism(m,pts,(0,0,h))
o=Mesh(furn,'Table • splayed pedestal, wood nosing & laminate panels')
lathe(o,iron,0,0,[(0,.86),(.05,.87),(.095,.81),(.16,.30),(.23,.19),(2.2,.19),(2.28,.41),(2.34,.64)],28)
o.box(iron,0,0,2.30,2.8,1.55,.093)
rimrect(o,edge,0,0,2.33,4.18,2.65,.153)
rimrect(o,table,0,0,2.48,4.04,2.51,.025,.11)
for i in (-1,1):
 rimrect(o,jade2,1.04*i,0,2.506,1.59,2.085,.012,.06)
tableob=o.emit(.016)
chairs=[]
for matl in seat:
 o=Mesh(furn,'Dining chair • slatted back  /  '+matl.name)
 # local +X faces the table
 for s in [-1,1]:
  o.bar(wood,(.69,.57*s,.027),(.62,.57*s,1.46),.108)
  o.bar(wood,(-.78,.57*s,.027),(-.66,.57*s,1.46),.11,.119)
  o.bar(wood,(-.66,.57*s,1.42),(-1.03,.6*s,3.37),.123,.119)
  o.bar(wood,(-.715,.57*s,.58),(.654,.57*s,.58),.053,.084)
  o.box(wood,-.02,.57*s,1.307,1.43,.094,.19)
 o.box(wood,.619,0,1.304,.09,1.20,.173)
 o.box(wood,-.722,0,.585,.087,1.20,.099)
 rimrect(o,matl,0,0,1.38,1.50,1.34,.17,.135)
 for j in [-1,0,1]:o.bar(wood,(-.7,.265*j,1.55),(-1.016,.273*j,3.2),.094,.078)
 o.box(wood,-.754,0,1.79,.088,1.2,.13)
 o.box(wood,-1.014,0,3.185,.126,1.31,.31)
 chairs.append(o.emit(.022))
for ob in [tableob]+chairs:furn.objects.unlink(ob)
def place(proto,pr,p,ang=0):
 obj=proto.copy();furn.objects.link(obj);obj.parent=pr;obj.location=p;obj.rotation_euler.z=rad(ang);return obj
def setting(x,y,rot=0,n=4):
 pr=group(furn,'Table group   /   %.1f, %.1f'%(x,y),(x,y,0),rot)
 place(tableob,pr,(0,0,0))
 for s in [-1,1]:
  for i in [-1,1]:
   if n<4 and i==s:continue
   place(random.choice(chairs),pr,(i*1.01,s*(1.52+random.random()*.34),0),-s*90+random.uniform(-6,6))
for y in [.50,7.0,13.55,20.94,27.36,34.34]:
 setting(-29.02+random.uniform(-.25,.25),y,random.uniform(-4,3))
for x in (-30,-22,-14,-6,2,10,18,26,33):
 setting(x,42.45,random.choice((0,1,90)))
for x in [-20,-12,2,11,20]:setting(x,49,0)
for y in (63,70.5,78,86,94,102,110):
 for x in (-5.5,5.6):setting(x,y,0)
for p in [(28.8,33),(27.8,25)]:setting(*p,90)


# Import the path geometry of both Northwest SVG drawings directly in survey feet.
sys.path.insert(0,str(P))
import plan
unit=plan.units
vectors=col('F    SVG    /    exact scale in survey feet')
unitcurves=col('Units • 103 closed footprints',vectors)
wallcurves=col('Walls • lease edges',vectors)
teal=mat('Registration   /   turquoise','0096a2')
ochre=mat('Registration   /   walls','f78233')
for which,db,c in [('Unit',plan.read('Units'),unitcurves),('Wall',plan.walls,wallcurves)]:
 for key,parts in db.items():
  cv=b.data.curves.new(which+'-'+key,'CURVE')
  cv.dimensions='3D' if which=='Wall' else '2D'
  cv.fill_mode='FULL' if which=='Wall' else 'NONE'
  cv.bevel_depth=.085 if which=='Wall' else .047;cv.bevel_resolution=0
  cv.materials.append(ochre if which=='Wall' else teal)
  for part in parts:
   spl=cv.splines.new('POLY');spl.points.add(len(part)-1)
   for pt,(x,y) in zip(spl.points,part):pt.co=(x,y,0,1)
   spl.use_cyclic_u=which=='Unit'
  obj=link(c,which+'-'+key,cv,(0,0,.07 if which=='Unit' else .18))
  obj.show_in_front=True;obj.hide_render=True
  obj['Source']='Northwest-'+which+'s.svg • origin (480,300) ft from upper left'
  obj['1 unit']='1 ft'
vectors.hide_render=True
# Side and return walls on the traced lease lines. Shopfront apertures and angled faces are built separately.
def partition(c,key,ids,h=10.38):
 p=unit[key]
 o=Mesh(c,'SVG • '+key+'  /  demising walls')
 for i in ids:
  (x,y),(xx,yy)=p[i],p[(i+1)%len(p)]
  o.bar(plaster,(x,y,h/2),(xx,yy,h/2),.31,h)
  o.bar(shadow,(x,y,.25),(xx,yy,.25),.329,.49)
 obj=o.emit();obj['Source']='Northwest-Units.svg  /  Unit-'+key
for key,ids in {'420':[0,4],'418':[0,3],'Court-corner':[0,1],'260':[0],'261':[0,1],'262':[0,1],'412':[1,3],'414':[3],'264':[0,1],'266':[0,1]}.items():partition(north,key,ids)
for key,ids in {'422':[0,1,2,5],'426':[4,5],'258':[0,1],'254':[0,1],'532':[1,2],'533W':[1,2],'533':[1,2],'524':[2,3,4,5],'526':[1,2],'522':[1,2]}.items():partition(mall,key,ids)
# No partition across the public passages.
# Continuous ceiling lids in four arms, suspended metal tee grid and pools of light
def dropped(c,n,x0,x1,y0,y1,h,pairs):
 o=Mesh(c,n)
 o.rect(plaster,x0,x1,y0,y1,h,h+.37)
 for x in np.arange(x0,x1,2):o.box(grout,x,(y0+y1)/2,h-.013,.022,y1-y0,.024)
 for y in np.arange(y0,y1,2):o.box(grout,(x0+x1)/2,y,h-.014,x1-x0,.022,.024)
 for k,(x,y) in enumerate(pairs):
  if not (x0<=x<=x1 and y0<=y<=y1):continue
  tube(o,plaster2,(x,y,h-.046),(x,y,h),.438,16)
  tube(o,shadow,(x,y,h-.066),(x,y,h-.04),.35,16)
  tube(o,lampmat,(x,y,h-.08),(x,y,h-.064),.275,16)
  if k%3==0:lamp('Recessed pool',(x,y,h-.25),46,.46,(1,.78,.55),(x,y,0),spot=91)
 for j,x in enumerate(np.arange(x0+5,x1,14)):
  for y in np.arange(y0+7,y1,18):
   o.box(plaster2,x,y,h-.032,1.91,1.91,.07)
   for i in range(5):ring(o,grout,x,y,h-.076,1.7-.27*i,1.7-.27*i,.036,.034)
 o.emit()
dropped(mall,'Eastern gallery • acoustic panels',38.4,178,-17,46,10.37,[(x,y) for x in range(41,175,6) for y in (3.4,11,19,27)])
dropped(mall,'Western gallery • acoustic panels',-161,-38.38,-17,48,10.41,[(x,y) for x in range(-153,-38,7) for y in (-10,-2,6,21,29,37)])
dropped(north,'Food stalls • soffit and recessed fixtures',-40,40,54.25,145,10.36,[(x,y) for y in range(58,140,7) for x in (-17,-7,6,18)])
# Directional fascia above the east & west galleries
for s in [-1,1]:
 x=s*38.43
 o=Mesh(mall,('East • Macy’s' if s==1 else 'West • North')+' lintel and trims')
 o.box(plaster,x+.66*s,15,13.64,1.3,79.7,6.52)
 o.box(white,x+.2*s,15,16.92,.76,79.8,.16)
 for y in [.1,30.3]:
  o.box(white,x-.1*s,y,10.97,.44,.688,.37)
  o.box(white,x-.33*s,y,11.09,.14,1.25,.165)
  o.box(plaster2,x+.04*s,y,13.67,.14,.079,6.39)
 o.box(white,x-.13*s,29.4,15.8,.26,1,.37)
 o.emit(.035)
 # Local views face -Y, rotated to face the correct side of center court
 parent=group(mall,('Macy’s' if s>0 else 'North')+'   /   wing directory',(x,14.85,11.39),-90*s)
 d=Mesh(mall,'Arched header and six changeable slats',parent)
 d.box(slate,0,-.122,1.30,10.14,.22,2.66)
 d.box(jade2,0,-.245,1.32,9.88,.071,2.44)
 for off,r,m in [(-.20,2.82,brown),(-.30,2.68,jade)]:
  d.prism(m,[(r*cos(pi*j/32),off,2.73+1.67*r/2.82*sin(pi*j/32)) for j in range(33)],(0,.122,0))
 d.box(alloy,0,-.18,2.77,9.72,.25,.19)
 d.box(brown,0,-.18,2.94,9.34,.16,.081)
 for i in range(6):d.box(white,0,-.31,.58+i*.29,.1,.047,.146)
 # Only legible destinations are set in full type.
 labels=[['All Shoes','Champs','L’Patricia'],['JEWELRY MASTER','','']] if s>0 else [['Foot Locker','',''],['','Antique Center','']]
 for side in [-1,1]:
  for row,u in enumerate(labels[int(side==1)]):
   xx=side*2.28;zz=2.02-.72*row
   d.box(black,xx,-.318,zz,3.63,.068,.56)
   if u:label(mall,u,(xx,-.37,zz),min(3.3,.28*len(u)),.32,white,pr=parent)
   else:
    for dz,w in [(-.055,1.95),(.06,2.35)]:d.box(plaster2,xx,-.363,zz+dz,w,.026,.046)
 d.emit(.047)
 label(mall,'Macy’s' if s>0 else 'North',(0,-.338,3.66),2.17,.479,black,'Arial Bold',pr=parent)
 label(mall,'W  I  N  G',(0,-.34,3.13),1.45,.166,brown,pr=parent)
# Center court frontages on the north side. Real chamfers at both corners are from the SVG.
def fascia(p,q,accent,opening=10.34):
 u,v=p;w,t=q;vec=V((w-u,t-v,0));a=math.atan2(vec.y,vec.x)
 l=vec.length
 pr=group(north,'Food hall • fascia segment',(u,v,0),math.degrees(a))
 o=Mesh(north,'Alternating tile, three courses',pr)
 # outward surface is local -Y.
 o.rect(ceramic,0,l,.015,.45,opening,14.25)
 o.rect(plaster,0,l,.21,.92,14.25,17.12)
 o.rect(white,0,l,-.046,.39,opening-.02,opening+.12)
 count=round(l/.375)
 for j in range(count):
  for k in range(3):
   o.box(accent if (j+k)%2==0 else ceramic,(j+.5)*l/count,-.012,11.15+k*.377,l/count-.021,.059,.357)
 o.emit(.009)
 # local cap to underside where front projects into the court
 if min(v,t)<54.249:
  a0,b0=(u,v),(w,t)
  xfar=q[0];xnear=p[0]
  loop=[(xnear,v,10.34),(xfar,t,10.34)]
  if t<54.249:loop.append((xfar,54.25,10.34))
  if v<54.249:loop.append((xnear,54.25,10.34))
  c=Mesh(north,'Splayed return • head and soffit')
  c.prism(white,loop,(0,0,.19))
  c.prism(plaster,[(xx,yy,16.73) for xx,yy,zz in loop],(0,0,.34))
  c.emit()
for key,j in [('420',3),('420',2),('418',2),('260',2),('Court-corner',3),('Court-corner',2)]:
 v=unit[key]
 fascia(v[(j+1)%len(v)],v[j],rubine if key in ['418','260'] else black)
# Food court entrance 19.75 ft from the traced neighboring shop lines
fl,fright=unit['418'][2][0],unit['260'][3][0];fc=(fl+fright)/2
fwidth=fright-fl;fy=unit['418'][2][1]
o=Mesh(north,'Marquee • decorated enamel panel')
o.box(plaster,fc,fy+.5,13.65,fwidth,1,6.64)
o.box(brown,fc,fy-.13,16.36,fwidth,.25,.55)
o.box(pearl,fc,fy-.26,13.15,fwidth-.1,.41,5.72)
for j in range(21):
 for k in range(3):
  o.box(mauve if (j+k)%2==1 and k<2 else white,fc+(j-10)*.814,fy-.479,14.63-k*.72,.789,.071,.71)
for k in [-1,1]:
 path(o,brass,[(fc-8.7+i*.62,fy-.57,12.92+.72*sin(i*.235+2.3)+k*.055) for i in range(29)],.029,8)
for j in range(17):
 xx=fc-8.6+j*1.06
 zz=11.19+(j%2)*1.19+.15*sin(j*1.3)
 theta=random.uniform(-.35,.35)
 o.prism(mauve,[(xx+dx*cos(theta)-dz*sin(theta),fy-.535,zz+dx*sin(theta)+dz*cos(theta)) for dx,dz in [(-.37,-.37),(.37,-.37),(.37,.37),(-.37,.37)]],(0,-.12,0))
o.box(gold,fc,fy-.26,10.24,fwidth,.67,.119)
o.emit(.028)
label(north,'THE  FOOD  COURT',(fc+.071,fy-.701,13.83),16.5,1.18,brown,'Arial Bold',dep=.192)
label(north,'THE  FOOD  COURT',(fc,fy-.914,13.93),16.5,1.18,salmon,'Arial Bold',dep=.103)
# Cased chase with incandescent lamps running back to the dining area
o=Mesh(north,'Marquee • festoon lamps and brass edges')
for x in [fl,fright]:
 o.box(white,x,fy+.61,5.17,.79,1.17,10.34)
 for h in [.38,8.5]:o.box(iron,x,fy+.61,h,.85,1.24,.31)
for x in [fc-6.55,fc+6.55]:
 o.box(bronze,x,76.73,10.18,.39,44.5,.31)
 for y in np.arange(54.6,98.95,.455):
  lathe(o,bulb,x,y,[(9.81,.04),(9.87,.135),(9.98,.14),(10.06,.081)],8)
 for y in [57,70,86,96]:lamp('Fairground lamps',(x,y,9.68),60,1.6,(1,.52,.25))
o.box(bronze,fc,54.72,10.17,13.28,.52,.37)
for x in np.arange(fc-6.25,fc+6.3,.455):
 lathe(o,bulb,x,54.59,[(9.77,.04),(9.86,.14),(9.97,.15),(10.06,.07)],12)
o.emit()


# Food outlets and the long illuminated passage beyond them.
def counter(name,x,y,w,rot,trimcol,closed=False,accent=None):
 parent=group(north,name,(x,y,0),rot)
 o=Mesh(north,'Glazed tile, worktop and shutter  /  '+name,parent)
 # local front edge at y=0, room to +Y.
 o.rect(white,-w/2,w/2,.1,7.6,9.78,10.36)
 for s in [-1,1]:
  o.box(ceramic,s*(w/2-.36),3.85,5.14,.7,7.63,10.28)
  for z in (.25,3.35,8.46):o.box(trimcol,s*(w/2-.36),.12,z,.756,.37,.205)
 o.box(ceramic,0,6.83,4.97,w,.27,9.94)
 # Return ledge and under-counter ribbing
 o.box(ceramic,0,1.9,1.51,w-1.28,2.63,3.02)
 o.box(black,0,1.976,.18,w-1.24,2.71,.36)
 o.box(trimcol,0,1.84,2.86,w-1.17,2.85,.35)
 for j in range(1,int(w*2)-2):
  o.box(plaster2,-w/2+.79+j*.5,.565,1.52,.03,.05,2.27)
 o.box(table,0,1.8,3.17,w-1.04,3.007,.18)
 o.box(alloy,0,5.52,3.14,w-1.12,1.83,.18)
 if closed:
  o.box(iron,0,.565,6.51,w-1.38,.077,6.63)
  for i in range(1,36):o.box(metalgrid,0,.503,3.24+i*.18,w-1.41,.087,.047)
  o.box(trimcol,0,.44,9.34,w-1.34,.42,.86)
 else:
  o.box(trimcol,0,3.4,8.71,w-.73,.6,2.12)
  for j in range(4):o.box(accent or brown,(j-1.5)*(w-.9)/4,3.069,8.71,(w-1.44)/4,.084,1.87)
  for j in range(int((w-1.3)*2)):
   for k in range(3):o.box(trimcol if (j+k)%2 else ceramic,-w/2+1+j*.50,6.64,3.91+k*.5,.486,.127,.484)
  for j in (-1,0,1):
   tube(o,iron,(j*w*.26,2.4,9.82),(j*w*.26,2.4,7.14),.043)
   lathe(o,pearl,j*w*.26,2.4,[(6.52,.225),(6.63,.43),(6.98,.37),(7.05,.15),(7.18,.101)],16)
  if w>10:
   o.box(black,-w*.34,1.4,3.62,1.3,1.26,.78)
   o.box(metalgrid,-w*.34,.82,4.25,1,.16,.64)
 o.emit(.014)
counter('418 • west serving bay',-16.75,54.25,14.75,0,rubine,False)
counter('260 • east serving bay',17.81,54.25,14.87,0,black,False,jade)
counter('West side • hall counter',-9.375,68.35,12.55,90,rubine)
counter('West side • second stall',-9.375,87,24.6,90,black,True)
counter('261 • hall counter',10.375,76.25,14.25,-90,rubine)
counter('262 • hall counter',10.375,91.6,16.5,-90,black,True)
counter('260 • corner',10.375,65.7,6.85,-90,black,True)
for x,y,sg in [(-19.38,109,1),(20.5,109,-1),(-19.38,129,1),(20.5,129,-1)]:
 counter('Inner court return',x,y,19.5,sg*90,rubine,True)
# Two returned serving bays, with splayed plan geometry.
for name in ['420','Court-corner']:
 o=Mesh(north,'Corner counter   /   '+name)
 p=unit[name];s=-1 if name=='420' else 1
 for j in [2,3]:
  a0,a1=p[j:j+2]
  for z,h,w,m in [(1.4,2.8,.9,ceramic),(3,.35,1.01,black),(3.23,.12,1.4,white),(.23,.41,.97,black),(8.92,.14,.6,black)]:
   o.bar(m,(*a0,z),(*a1,z),w,h)
  t=V((*a1,0))-V((*a0,0));l=round(t.length*2)
  for ii in range(l):
   for k in range(2):
    aa=V((*a0,1.31+.48*k))+t*(ii+.02)/l
    o.bar(black if (k+ii)%2 else white,aa,aa+t*.92/l,.962,.449)
 for j in [2,3,4]:
  x,y=p[j]
  o.box(ceramic,x,y,5.17,.93,.95,10.34)
  for z in (.36,3.39,8.41):o.box(black,x,y,z,1.04,1.04,.21)
 o.box(iron if s<0 else plaster2,s*32,55,5.14,15,.3,10.28)
 o.box(black,s*35,51.11,7.06,8,.29,.56)
 o.box(metalgrid,s*35,51.23,5,7.48,.21,3.98)
 for k in range(2):
  for i in range(14):o.box(black if (k+i)%2 else white,s*35+(i-6.5)*.49,50.938,7.56+k*.48,.456,.265,.469)
 if s>0:
  o.box(rubine,29,56,3.5,3.8,3.1,7)
  o.box(white,29,54.38,4.4,3.35,.12,3.77)
  o.box(rubine,29,54.25,5.94,3.35,.127,.82)
  o.box(metalgrid,29,54.25,.5,3.35,.127,.39)
  lathe(o,white,28.91,53.04,[(3.2,.38),(3.4,.71),(3.94,.8),(4.51,.15)],24)
 o.emit(.025)
# Inner dining hall, with a cool blue-lit patch visible in the reverse shot.
o=Mesh(north,'Inner food court • recessed hall and soffit')
o.box(plaster,.48,144,5.13,41,1.0,10.30)
o.box(aqua,-9.63,97.28,5.62,.48,6.2,8.64)
o.box(aqua,-14.37,100.04,5.45,9.2,.33,8.3)
o.box(white,15.63,100.3,5.2,10.5,.4,10.37)
for y in [67.8,83.4,99.65]:
 for x in [fl,fright]:
  o.box(white,x,y,5.22,1.1,1.1,10.4)
  for z in [2.44,8.68]:o.box(black,x,y,z,1.17,1.17,.23)
o.box(white,fc,99,9.58,fwidth,.54,1.46)
for i in range(39):
 for j in range(2):
  o.box(rubine if (i+j)%2 else white,fc+(i-19)*.5,98.66,9.35+.5*j,.47,.13,.47)
o.emit(.019)
lamp('Food court wash',(-8.41,88.6,6),170,4,(.33,.80,1),(-16,98,5))
# General mall shopfront construction. Local entrance faces -Y.
def grille(o,w,y,h,m,base=.14):
 o.box(iron,0,y,base+.11,w,.24,.18)
 for z in np.arange(base+.22,h,.214):o.box(m,0,y,z,w,.085,.034)
 for j in range(int(w/.54)):
  x=(j-int(w/.54)/2)*.54
  o.box(m,x,y+.043,(h+base)/2,.023,.04,h-base)
 for x in [-w/2,w/2]:o.box(iron,x,y,h/2,.16,.24,h)
def window(name,x,y,ang,w,n,kind=0,col=mall,h=10.34):
 pr=group(col,name,(x,y,0),ang)
 o=Mesh(col,'Display  /  '+name,pr)
 m=(iron,brown,jade2,alloy,white)[kind%5]
 mt=back if kind!=4 else white
 o.box(mt,0,8,h/2,w,.48,h)
 for s in [-1,1]:
  o.box(m,s*(w/2-.17),3.95,h/2,.33,8,h)
  o.box(plaster2,s*(w/2-.17),-.075,h/2,.33,.2,h)
 o.box(m,0,.1,h-.56,w,.49,1.11)
 o.box(black,0,.3,.26,w,.23,.49)
 o.box(iron,0,.1,h-1.21,w,.36,.18)
 for i in range(n+1):
  xx=w*(i/n-.5)
  o.box(m,xx,.18,h/2,.107,.27,h)
  if i!=n:
   if kind in [1,2,4]:
    o.box((plaster,jade,rubine,plaster2,white)[kind],xx+w/n/2,4,4.52,w/n-.08,.1,8.97)
   o.poly(darkpane,[(xx,.12,.28),(xx+w/n,.12,.28),(xx+w/n,.12,h-1.1),(xx,.12,h-1.1)])
 if kind==0 or kind==3:grille(o,w-.73,.73,h-1.13,metalgrid)
 if kind==4:
  for i in range(n):
   x1=w*((i+.5)/n-.5)
   o.box(white,x1,.99,h-1.28,w/n-.25,.4,.2)
   tube(o,lampmat,(x1,1.23,h-1.45),(x1,1.23,h-1.38),.21)
 o.emit(.017)
 return pr
# Receding side walls. Interior storefronts do not imply 2017 tenants from the older leasing plan.
for x0,x1,y,a,n in [(40,175,29.75,0,7),(40.25,175,-.5,180,7),(-159,-79.875,45,0,4),(-159,-54.125,-15.875,180,5)]:
 for j in range(n):
  xx=x0+(x1-x0)*(j+.5)/n
  kind=(j+int(a/90)+(1 if x0<0 else 0))%4
  window(('E' if xx>0 else 'W')+'  /  shop bay '+str(j),xx,y,a,(x1-x0)/n,4,kind)
# End returns facing the central court.
leftshop=window('Unit 258 • black glazed surround',40,37.60,-90,15.74,4,0,h=14.13)
o=Mesh(mall,'Closed salon • deep black fascia',leftshop)
o.box(black,0,-.31,12.17,15.46,.63,3.78)
o.box(iron,-4.93,-.35,5.25,3.19,.55,10.5)
o.emit()
label(mall,'L’ Patricia',(-4.92,-.72,2.28),2.75,.37,white,'Georgia',pr=leftshop)
display=window('Unit 531 • lighted window',40.24,-12.62,-90,24.34,6,4)
o=Mesh(mall,'White window • lease notice',display)
o.box(white,0,-.05,9.25,24.34,.5,2.08)
o.box(aqua,-1,1,4.1,5.51,.25,6.4)
o.emit()
label(mall,'NOW',(-1,.854,5.14),3.22,.87,white,pr=display)
label(mall,'AVAILABLE',(-1,.854,4.14),4.76,.63,white,pr=display)
lamp('Display • cool',(39.7,-11,8.2),210,9,(.68,.84,1),(44,-11,4),4)
# West view includes the shuttered bays behind the freestanding displays.
window('Unit 422 • vacant glass',-59.72,45,0,40.37,8,1)
window('Unit 526 • shutter',-46.93,-15.88,180,14.37,3,0)
o=Mesh(mall,'Sightline limits and occasional wall panels')
for side in [-1,1]:
 o.box(shadow,side*155,15,5.19,2,72,10.39)
for y in (-15.82,44.76):
 for x in (-80,-120):
  o.box(plaster,x,y,5.18,2.03,2.03,10.36)
  o.box(jade,x,y,8.5,2.08,2.08,.31)
  o.box(jade,x,y,2.8,2.08,2.08,.31)
o.box(plaster,-39.63,-20.46,6,.43,9.22,12)
o.box(white,-39.65,46.15,5.21,.38,2.3,10.42)
o.emit()
# Recessed crossing in the low east passage
for x,y in [(68,9),(88,21),(109,9),(130,21),(-53,35),(-70,4),(-93,15),(-123,14)]:
 lamp('Gallery pool',(x,y,9.75),144,8,(1,.80,.61),(x,y,0),6)


# The 80 ft lease edge and adjacent returns. Store depth behind the grille is illustrative.
left0,palY=plan.pr[0];right0=plan.pr[1][0]
mid=(left0+right0)/2
o=Mesh(south,'Palais Royal • header on 80 ft SVG front')
o.rect(white,left0,right0,palY-1,palY,10.68,17.1)
o.rect(plaster2,left0,right0,palY-.17,palY+.28,16.76,17.1)
o.box(black,mid,palY+.09,10.86,80.2,.85,.93)
o.box(alloy,mid,palY+.09,10.37,80.25,.93,.086)
o.rect(plaster,left0,right0,palY-29,palY,10.7,11.1)
o.rect(pearl,left0,right0,palY-29,palY-28.3,0,11)
o.rect(ceramic,left0,right0,palY-28.2,palY,-.1,-.009)
for x in [left0,mid-24.45,mid+24.45,right0]:
 o.box(white,x,palY-13.94,5.4,.45,27.8,10.82)
 o.box(alloy,x,palY-.05,5.21,.31,.43,10.42)
for x in [-34,-26.5,-19,-11.5,-4,3.5,11,18.5,26,33.5]:
 for y in [-28.5,-35.2,-43.2,-51]:
  o.box(sign,x,y,10.635,4,.74,.1)
o.emit(.028)
# Channel letters black on ivory, white halo, reverse side of the concourse
label(south,'PALAIS ROYAL',(mid,-24.92,13.9),45,3.68,sign,'Arial Narrow',180,.11,spacing=1.15)
label(south,'PALAIS ROYAL',(mid,-24.605,13.91),44.86,3.63,black,'Arial Narrow',180,.222,spacing=1.15)
o=Mesh(south,'Closed security grille • brushed aluminum')
grille(o,48.86,palY-.51,10.51,alloy)
for x in [mid-16,mid,mid+16]:o.box(alloy,x,palY-.4,5.21,.11,.18,10.4)
o.emit()
for x in [-32,32.5]:
 pr=window('Palais • end showcase',x,palY,180,15.28,3,4,south,10.51)
 d=Mesh(south,'Backlit case • stationery',pr)
 d.box(iron,0,.22,8.69,11.36,.13,.67)
 for j in range(3):
  d.box(plaster2,(j-1)*3.25,1.9,1+j*.23,2.81,1.83,1.99+j*.46)
  d.box([jade,rubine,white][j],(j-1)*3.25,1.54,2.33+j*.47,2.14,.91,.63)
 d.emit()
 label(south,'S I G N A T U R E',(0,.09,8.69),4.5,.315,sign,pr=pr)
 lamp('Palais window',(x,palY-1,8.38),116,5,(.87,.94,1),(x,palY-1.6,3),2)
# Shallow suggestion of store fixtures behind the shutters
o=Mesh(south,'Store fixtures behind the grille • indicative')
for x in [-20,-12,-4,4,12,20]:
 for y in [-32,-40,-47]:
  o.box(plaster2,x,y,.24,5.77,2.2,.48)
  for z in [1.45,3.15,4.91]:
   o.box(white,x,y,z,5.8,2.4,.1)
   for j in [-1,0,1]:
    width=random.uniform(1.1,1.7)
    for k in range(random.randint(2,5)):
     o.box(random.choice([jade,white,mauve,rubine,salmon,plaster,iron]),x+j*1.78,y,z+.15+.2*k,width,1.3,.2)
  for j in [-1,1]:o.box(iron,x+j*2.64,y,2.6,.13,.41,5.2)
o.emit(.02)
for x in [-17,0,17]:
 lamp('Palais ceiling',(x,-36,10.26),510,16,(.91,.94,1),(x,-36,0),12)
lamp('Palais halo',(0,-21,15.9),155,44,(.85,.91,1),(0,-25,13.4),1)


# Equivalent broad bounce at the platform and inside the wells. Kept separate from physical fixture geometry.
lamp('Stage • diffused pool',(0,15,21.54),1375,20,(1,.85,.87),(0,15,1),18)
lamp('Vault • reflected stage wash',(0,15,7.94),1560,22,(.88,.93,1),(0,15,28),23)
lamp('East • display wash',(36,-8,8.77),111,6,(.68,.83,1),(41,-8,5.22),2)
lamp('Court ceiling bounce',(0,16,16.05),303,12,(.88,.81,.74),(33,12,16.4),8)


# Western approach merchandise kiosks as they appear between 04:29 and 04:38.
phone=mat('Cart   /   carmine','cc2943',rough=.32)
poster=mat('Cart   /   blue card','24578c',rough=.3)
green=mat('Cart   /   green kiosk','128658',rough=.38)
silk=mat('Cart   /   gray-green vinyl','52605a',rough=.35,pattern=('67716c',2))
o=Mesh(cart,'West kiosk • display cases, wood cabinets & handset trays')
for x in [-58,-54.2,-50.3]:
 for y in [18.82,24.62]:
  rimrect(o,wood,x,y,.12,3.87,2.17,1.69,.071)
  o.box(iron,x,y,.14,3.76,2.08,.22)
  o.box(alloy,x,y,1.88,3.88,2.16,.113)
  for xx in [x-1.897,x+1.897]:
   for yy in [y-1.027,y+1.028]:
    o.box(edge,xx,yy,2.69,.093,.093,1.71)
  for yy in [y-1.026,y+1.026]:
   o.poly(darkpane,[(x-1.88,yy,1.89),(x+1.88,yy,1.89),(x+1.88,yy,3.49),(x-1.88,yy,3.49)])
  tile(o,glass,x,y,3.49,3.81,2.039)
  ring(o,alloy,x,y,3.51,3.88,2.13,.079,.088)
  for j in range(4):
   for l in [-1,1]:
    xx=x+(j-1.5)*.76
    o.box(random.choice([black,white,rubine,green,jade]),xx,y+l*.41,2,.54,.69,.09)
    o.box(black,xx,y+l*.41,2.065,.34,.53,.053)
for x in [-59.54,-48.81]:
 o.box(wood,x,21.72,1.68,1.67,7.99,3.34)
 o.box(white,x,21.72,3.37,1.93,8.07,.10)
 for i in range(4):
  o.box(wood,x-.83,18.75+i*2,1.63,.05,1.96,3.21)
  o.box(black,x-.87,18.75+i*2,2.76,.07,.13,.128)
for y in [21.17,24.7]:
 o.box(phone,-60.422,y,1.56,.077,2.82,2.29)
 label(cart,'$40',(-60.48,y,1.79),2.1,.77,white,'Arial Bold',-90)
 label(cart,'UNLIMITED',(-60.48,y,.96),2.1,.21,white,'Arial Bold',-90)
o.box(poster,-60.288,18.74,3.8,.12,1.82,.81)
label(cart,'UNLIMITED',(-60.386,18.74,3.81),1.566,.19,white,'Arial Bold',-90)
for i,txt in enumerate(['We Can','Fix It']):
 if i==0:o.box(white,-53.96,17.71,1,3.55,.11,1.52)
 label(cart,txt,(-53.96,17.632,1.39-i*.69),2.94,.51,phone)
o.box(salmon,-49.31,18.24,4.06,.42,.79,1.06)
for i in range(6):o.box(white,-49.54,18.22,4.42-i*.103,.033,.55,.039)
o.emit(.022)
def kiosk(x,y,tarp=False):
 o=Mesh(cart,('Covered' if tarp else 'Maple')+' • arched kiosk')
 w,d=11.92,7.4
 o.box(iron,x,y,.21,w-.4,d-.44,.41)
 rimrect(o,wood,x,y,.38,w,d,2.91,.32)
 rimrect(o,edge,x,y,3.28,w+.15,d+.14,.11,.35)
 rimrect(o,table,x,y,3.38,w+.31,d+.29,.142,.45)
 for s in [-1,1]:
  for j in range(6):
   o.box(white,x+s*w*.5,y,.62+j*.454,.105,6.7,.415)
  for j in range(4):
   xp=x-4.39+j*2.93
   o.box(wood,xp,y+s*d/2,1.86,2.84,.087,2.67)
   o.box(iron,xp,y+s*(d/2+.07),2.56,.37,.061,.039)
  for r in [-1,1]:
   xx=x+s*4.84;yy=y+r*2.85
   o.box(white,xx,yy,6,.34,.34,5)
   o.box(alloy,xx,yy,3.61,.48,.49,.16)
   o.box(brass,xx,yy,8.27,.43,.43,.18)
  o.box(bronze,x,y+s*3.75,8.27,12.3,.13,.18)
  o.box(white,x,y+s*3.45,8.15,12.27,.49,.24)
  for j in range(-2,3):
   xx=x+j*2.29;yy=y+s*3.46
   tube(o,iron,(xx,yy,7.97),(xx,yy,8.16),.173)
   tube(o,lampmat,(xx,yy,7.89),(xx,yy,7.98),.138)
  for j in [-6.16,-3.08,0,3.08,6.16]:
   def barpos(a):return (x+j,y+s*3.79*cos(a),8.29+1.19*sin(a))
   for i in range(9):
    a=i*pi/18;b2=a+pi/18
    o.bar(brass,barpos(a),barpos(b2),.125)
    if j<6.15:
     a0,a1=V(barpos(a)),V(barpos(b2))
     o.poly(pearl,[a0,a1,a1+V((3.08,0,0)),a0+V((3.08,0,0))])
 if tarp:
  rings=[]
  for z,rx,ry in [(0.09,6,3.51),(.38,6.23,3.85),(3.38,6.24,3.97),(4.45,5.95,3.77),(7.7,5.06,3.36),(8.01,5.03,3.33)]:
   ringpts=[]
   for k in range(112):
    a=2*pi*k/112
    r=1+.014*sin(13*a+.21*z)+.021*cos(25*a-.36*z)
    def shape(q):return math.copysign(abs(q)**.33,q)
    ringpts.append((x+rx*r*shape(cos(a)),y+ry*r*shape(sin(a)),z+.071*sin(8*a+z)))
   rings.append(ringpts)
  for aa,bb in zip(rings,rings[1:]):
   for j in range(112):o.poly(silk,[aa[j-1],aa[j],bb[j],bb[j-1]])
 o.emit(.01)
 if not tarp:lamp('Kiosk lights',(x,y,7.74),108,6,(1,.75,.54),(x,y,0),4)
kiosk(-54.33,2.42)
kiosk(-77,24.1,True)
kiosk(-77,-1.4,True)
o=Mesh(cart,'High stool • wood, bent tube and footrest')
for x,y in [(-54.1,8.55),(-76,4.65)]:
 for dx in [-1,1]:
  for dy in [-1,1]:
   tube(o,alloy,(x+dx*.72,y+dy*.71,0),(x+dx*.58,y+dy*.57,2.55),.041)
   tube(o,alloy,(x+dx*.665,y+dy*.658,.93),(x+dx*.665,y-dy*.658,.93),.039)
  tube(o,alloy,(x+dx*.58,y+.57,2.43),(x+dx*.6,y+.8,4.15),.048)
  tube(o,alloy,(x+.665,y+dx*.65,.93),(x-.665,y+dx*.65,.93),.039)
 rimrect(o,wood,x,y,2.45,1.38,1.43,.105)
 o.box(wood,x,y+.74,3.95,1.39,.08,.54)
o.emit()
# Street furniture at the food court jambs
o=Mesh(cart,'Food hall • recycling units and cylindrical bins')
for x,y in [(-23,36.9),(23.12,35.4),(11.34,52.9),(29.5,42),(-55,28),(104,24),(69,4.5)]:
 lathe(o,black,x,y,[(0,1.01),(.21,1.03),(2.72,1.03),(2.81,1.078),(2.91,1.04),(2.97,.56),(2.71,.52)],28)
 lathe(o,alloy,x,y,[(2.72,1.046),(2.76,1.046)],28)
for x in [-22,18.47]:
 rimrect(o,green,x,37.86,0,2.79,2.12,4.51)
 rimrect(o,green,x,37.63,4.46,2.74,1.73,.61)
 o.box(white,x,36.761,2.983,1.71,.136,2.31)
 o.box(black,x,36.676,3.38,1.30,.133,.62)
 o.box(green,x,36.624,3.37,1.1,.072,.39)
o.emit(.04)
# Tall crossing at the next west gallery, read behind the covered carts.
o=Mesh(mall,'Distant display • context only')
o.box(plaster2,-105,14.65,9.05,1.4,34,2.62)
o.box(iron,-105.72,14.65,8.86,.18,8.5,1.57)
o.box(alloy,-135,14.65,1.92,11,15,3.84)
o.box(black,-135,14.65,3.41,9.6,13.5,2.98)
o.box(rubine,-135,14.65,5.65,11,14,.44)
for i in range(-5,6):
 o.box(bulb,-129,14.65+i,5.57,.08,.34,.46)
o.box(white,-148,15,5,2,60,10)
o.emit()
for x in [-132,-108,92,123,145]:
 lamp('Corridor fill',(x,15,8.6),300,13,(1,.78,.6),(x,15,0),14)
# Two benches and the glazed directory glimpsed down the main passage
o=Mesh(mall,'Concourse • benches & cross-hall sign')
for x,y in [(89,15),(130,15),(-94,24)]:
 for s in [-1,1]:
  o.box(wood,x,y+s*2.93,.92,2.33,.136,1.84)
  o.box(black,x,y+s*2.93,.25,1.87,.21,.43)
 for i in range(6):o.box(wood,x-.86+i*.34,y,1.43,.26,5.8,.123)
 for i in range(3):o.box(wood,x+1.07,y,1.81+i*.43,.11,5.8,.34)
for y in [11,19]:
 for x in [111,116]:o.box(iron,x,y,4.44,.21,.21,8.88)
 o.box(alloy,113.5,y,8.67,5.3,.33,.33)
o.box(jade2,115,15,4.84,.32,5.8,6.04)
o.box(iron,115,15,1,.53,6.4,1.97)
o.box(sign,115,15,7.87,.37,6,.28)
o.emit()

# Additional low-level pools in the receding galleries & store display.
for x,y in [(-66,22),(-66,6),(-87,14),(-98,33),(-79,38),(58,9),(73,18),(111,13),(136,13)]:
 lamp('Gallery • kiosk fill',(x,y,9.88),174,9,(1,.74,.47),(x,y,2),8)
lamp('Gallery • back wall wash',(125,14.2,6.45),290,9,(1,.79,.69),(155,15,4),4)
lamp('Food hall • counter wash',(-10,46,8.2),94,9,(1,.70,.52),(-16.5,57,4.1),4)
lamp('Food hall • counter wash',(11,46,8.2),150,9,(1,.76,.61),(18.5,57,4.1),4)
lamp('East • shop window',(38,-9,6),213,9,(.73,.88,1),(44,-10,3),5)
lamp('West • phone kiosk',(-62,17,7.69),194,4,(1,.8,.61),(-60,21,2.4),6)
lamp('West • glazed carts',(-64,3.7,8.88),170,6,(1,.78,.64),(-55,3,2.1),5)
lamp('Distant hall • soft blue',(-7,92,8.85),143,7,(.64,.9,1),(-7,99.2,5),5)
lamp('Corridor • recess under terminal sign',(124,15,8.9),239,10,(.9,.78,.61),(132,15,2),9)
# Small fixtures in the dim east aisle
o=Mesh(mall,'Gallery • portal trim, silver panels and grille tracks')
for s in [-1,1]:
 y=15+s*15.24
 for x in [40.5,60.46,80.13,100.41,121.09]:
  o.box(white,x,y,5.21,.68,.57,10.42)
  o.box(shadow,x,y,.31,.73,.62,.62)
  o.box(brass,x,y,9.71,.72,.63,.17)
 for i in range(5):
  xx=51.4+i*19.95
  o.box(iron,xx,y-s*.04,9.67,17.8,.39,1.01)
  o.box(brass,xx,y-s*.23,9.12,17.82,.09,.062)
for x in (44.5,62.5,84.5):
 o.box(plaster2,x,15,10.19,1.45,29.7,.3)
for x,y in [(-45,43),(-69,31),(-100,26),(52,25),(38,27)]:
 lathe(o,iron,x,y,[(0,.79),(.1,.82),(2.65,.82),(2.71,.86),(2.8,.60),(2.74,.49)],24)
o.emit(.015)
# The plantings and stonework leave the principal sightlines open.
exec(compile((P/'finish.py').read_text(),str(P/'finish.py'),'exec'))
