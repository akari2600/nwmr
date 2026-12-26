"""Northwest Mall / Exterior study. Blender 5, factory startup, in feet. Run in a fresh process only."""
import bpy as b, math, random, sys, os
from math import sin,cos,pi,radians as rad
from mathutils import Vector as V
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'exports'
b.ops.wm.read_factory_settings(use_empty=True)
S=b.context.scene
S.unit_settings.system='IMPERIAL'
S.unit_settings.length_unit='FEET'
S.unit_settings.scale_length=.3048
S['Coordinates']='1 Blender unit = 1 foot. X points to Foley’s, Y to food court. Z=0 plaza. Plan grid 10 / 12.'
S['Status']='Reconstruction study • plan-aligned, dimensions provisional. See docs/field-notes.md.'
S.render.engine='CYCLES';S.cycles.samples=12;S.cycles.use_denoising=True;S.cycles.max_bounces=5
S.cycles.transparent_max_bounces=10
S.render.resolution_percentage=100
S.render.image_settings.file_format='PNG'
S.view_settings.view_transform='AgX'
S.view_settings.look='AgX - Medium High Contrast'
random.seed(38)
def col(n):
 c=b.data.collections.new(n);S.collection.children.link(c);return c
shell=col('01   Mall  /  plan envelope')
west=col('02   JCPenney  /  stepped west anchor')
east=col('03   Foley’s  /  east anchor')
entry=col('04   Entrances & canopies')
terrace=col('05   Roof steps & minor lights')
plant=col('06   Roof equipment  /  indicative')
court=col('07   COURT  /  transverse vault')
arcade=col('08   FOLEY’S WALK  /  longitudinal vault')
site=col('09   Site  /  diagrammatic')
cams=col('10   Survey cameras & daylight')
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
wall=mat('Buff precast','d7cfc0',pattern=('b9ad99',.2))
ivory=mat('Ivory folded metal','e7e3d8',.25,.42)
edge=mat('Silver caps','c3c2b9',.46,.36,('f2eee4',1.5))
frame=mat('Structural aluminum','80898c',.42,.37)
dark=mat('EPDM & seals','292e33',.18,.58)
gravel=mat('Ballasted roof','564941',0,.91,('938574',2.4))
patch=mat('Roof repairs','93897d',0,.9,('b5afa2',.65))
stone=mat('Fluted concrete','a89e91',0,.9,('d3cbbd',.48))
buff=mat('West infill','8e8171',0,.8,('bcad98',.45))
brick=mat('Foley’s ironspot brick','654332',0,.8,('956f57',2.3))
joint=mat('Brick recess','573e36')
plaza=mat('Walkways','c8c0b4',0,.86,('aca79d',.45))
ground=mat('Matte site','84827c',0,.9,('898883',.016))
floor=mat('Well finish','988472')
sage=mat('Mall trim','496e69',.2)
red=mat('Sign return','763527')
copper=mat('Bronze','87563b',.55)
shop=mat('Recessed storefronts','243741',.45,.26)
def glass_material():
 m=mat('GLASS  /  common clear glazing  •  adjust AGE','7597a6')
 nt=m.node_tree;nodes=nt.nodes;nodes.clear()
 def node(n,x,y):
  o=nodes.new('ShaderNode'+n);o.location=(x,y);return o
 out=node('OutputMaterial',540,0);mix=node('MixShader',280,0)
 tr=node('BsdfTransparent',-10,0);tr.inputs[0].default_value=(.94,.94,.94,1)
 gl=node('BsdfAnisotropic',-10,-160);gl.inputs['Color'].default_value=(1,1,1,1)
 fr=node('Fresnel',-210,240);fr.inputs['IOR'].default_value=1.51
 age=node('Value',-920,-330);age.name='AGE';age.label='Surface age   •   0 clean / 1 hazy';age.outputs[0].default_value=.075
 noise=node('TexNoise',-690,-65);noise.inputs['Scale'].default_value=2.4
 tc=node('TexCoord',-920,12)
 def mathn(op,x,y,v,mul=1,add=0):
  a=node('Math',x,y);a.operation=op;nt.links.new(v,a.inputs[0]);a.inputs[1].default_value=mul;a.inputs[2].default_value=add;return a
 L=nt.links.new;L(tc.outputs['Object'],noise.inputs['Vector'])
 dirt=mathn('MULTIPLY',-490,-270,age.outputs[0]);L(noise.outputs[0],dirt.inputs[1])
 rough=mathn('MULTIPLY_ADD',-270,-270,dirt.outputs[0],.65,.038);L(rough.outputs[0],gl.inputs['Roughness'])
 refl=mathn('MULTIPLY_ADD',15,225,fr.outputs[0],1.75,.015);L(refl.outputs[0],mix.inputs[0])
 L(tr.outputs[0],mix.inputs[1]);L(gl.outputs[0],mix.inputs[2]);L(mix.outputs[0],out.inputs[0]);return m
glass=glass_material()
# Group disconnected components by trade. All seams, caps and fasteners are geometry.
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


# Axial coordinate u, transverse v. Systems are rotated into the mall grid at their roots.
def vault(C,name,origin,rotation,L,R,rise,N,K,fan):
 root=group(C,name,origin,rotation);root['Length ft']=L;root['Span ft']=2*R;root['Barrel bays']=N
 root['Reference']='Drone 00:17–01:02, 02:30–02:54' if fan else 'Drone 01:08–01:28'
 root['Confidence']='Approximate outline. Hardware, support sizes and concealed structure interpreted.'
 a=L/2;g=Mesh(C,'01 | Individual lights',root);steel=Mesh(C,'02 | Structural arch ribs & purlins',root)
 cap=Mesh(C,'03 | Pressure caps & perimeter flashings',root);rub=Mesh(C,'04 | Glazing gaskets',root)
 bolts=Mesh(C,'05 | Hex fasteners',root);end=Mesh(C,'06 | Fanlight tracery' if fan else '06 | Solid gables',root)
 vents=Mesh(C,'07 | Extract cowls & leads',root);well=Mesh(C,'08 | Curb, inner reveals & lower truss',root)
 ring(well,dark,0,0,.18,L+.65,2*R+.65,.36,.65)
 ring(well,edge,0,0,.39,L+.74,2*R+.74,.11,.68)
 z=.45; dz=rise+z
 points=[(-R,z+rise*i/2) for i in range(2)] if rise else []
 points.extend([(-R*cos(i*pi/K),dz+R*sin(i*pi/K)) for i in range(K+1)])
 if rise:points.extend([(R,dz-rise*i/2) for i in [1,2]])
 xs=[-a+i*L/N for i in range(N+1)]
 w=.20 if fan else .135
 def rail(obj,m,p,q,width,h,axis):obj.bar(m,p,q,width,h,axis)
 for j,((v,h),(v2,h2)) in enumerate(zip(points,points[1:])):
  d=V((0,v2-v,h2-h));n=V((0,-d.z,d.y)).normalized()
  for i,u in enumerate(xs):
   p=V((u,v,h));q=p+d
   if i<N:
    step=V((L/N,0,0))
    g.poly(glass,[p,p+step,q+step,q])
   size=w if i not in [0,N] else w*2.4
   rail(steel,frame,p-n*.18,q-n*.18,size,.34,(1,0,0))
   rail(rub,dark,p+n*.016,q+n*.016,size+.048,.042,(1,0,0))
   rail(cap,edge,p+n*.067,q+n*.067,size,.092,(1,0,0))
   for t in ([.14,.5,.86] if fan else [.18,.81]):
    center=p+d*t+n*.11
    bolts.cyl(frame,center,center+.044*n,.047 if fan else .035,6)
 for j,(v,h) in enumerate(points):
  n=V((0,v,max(0,h-dz))).normalized()
  p=V((-a,v,h));q=V((a,v,h))
  for obj,m,offset,width,height in [(steel,frame,-.13,w*.8,.25),(rub,dark,.018,w+.03,.055),(cap,edge,.064,w*.8,.075)]:
   obj.bar(m,p+offset*n,q+offset*n,width,height,n)
  for i,u in enumerate(xs[:-1]):
   for t in [.25,.75]:
    c=V((u+L/N*t,v,h))+n*.1;bolts.cyl(frame,c,c+.038*n,.038,6)
 for s in [-1,1]:
  u=s*a
  def polar(r,i,ofs=0):return (u+s*ofs,-r*cos(pi*i/K),dz+r*sin(pi*i/K))
  if fan:
   # Seven glazed annuli around a semicircular hub
   g.poly(glass,[polar(R/8,i) for i in range(K+1)][::-s])
   for i in range(K):
    end.bar(ivory,polar(R/8,i),polar(R,i),.115,.21,(1,0,0))
    for k in range(1,9):
     r=R*k/8
     end.bar(edge,polar(r,i),polar(r,i+1),.125 if k<8 else .48,.20 if k<8 else .49,(1,0,0))
     if k<8:g.poly(glass,[polar(r,i),polar(r,i+1),polar(r+R/8,i+1),polar(r+R/8,i)][::s])
   end.box(ivory,u,0,z+.05,.43,R*2,.26)
   # Vented lower panels in the two long faces
   p=V((0,s*(R-.2),z+1.26));axis=V((0,s,0))
   vents.box(frame,0,s*(R-.14),z+1.26,2.6,.42,2.45)
   for start,stop,r,m in [(0,.75,1.15,frame),(.74,.87,1.2,edge),(.87,1.55,1.06,frame),(1.47,1.6,.80,dark),(1.59,1.72,.62,edge)]:
    vents.cyl(m,p+axis*start,p+axis*stop,r,32)
  else:
   pts=[(u,v,h) for v,h in points]
   end.prism(ivory,pts,(s*.13,0,0))
   for p,q in zip(pts,pts[1:]):end.bar(edge,p,q,.2,.22,(1,0,0))
   if s==-1:
    for y in [-3,3]:
     vents.cyl(frame,(u,y,2.7),(u-.48,y,2.7),.85,32)
     vents.cyl(dark,(u-.49,y,2.7),(u-.56,y,2.7),.74,32)
     for l in range(-4,5):vents.box(frame,u-.57,y,2.7+l*.14,.06,2*math.sqrt(.7**2-(l*.14)**2),.045)
    for l in range(24):
     def cable(i):return (u-.29,i/4-3,.33+2.03*((i-12)/12)**4)
     vents.cyl(dark,cable(l),cable(l+1),.045,8)
 # Opening below glass, recessed lining and structural lattice on the four sides
 depth=origin[2]-10
 ring(well,stone,0,0,-depth/2,L+.72,R*2+.72,depth,.50)
 ring(well,ivory,0,0,-depth+.25,L,R*2,.44,.4)
 well.box(floor,0,0,-origin[2]+.08,L,R*2,.15)
 if fan:
  for side in range(4):
   def line(u,h):
    t=side*pi/2
    return (u*cos(t)-(R-.5)*sin(t),u*sin(t)+(R-.5)*cos(t),h)
   for h in [-.12,-2.55]:well.bar(frame,line(-a,h),line(a,h),.2)
   for j in range(16):
    left=-a+L*j/16
    well.bar(frame,line(left,-.12),line(left,-2.55),.115)
    well.bar(frame,line(left,-.12 if j%2 else -2.55),line(left+L/16,-2.55 if j%2 else -.12),.115)
  for u in [-a+.7,a-.7]:
   for v in [-R+.7,R-.7]:well.box(wall,u,v,-origin[2]/2,1.65,1.65,origin[2])
 else:
  for x in range(-60,61,20):
   for s in [-1,1]:well.box(wall,x,s*(R+.6),-origin[2]/2-.15,1.3,1.4,origin[2]-.3)
 # Dark backing set below the reveal, avoiding light leaks under an otherwise open roof
 ring(well,dark,0,0,-origin[2]+5,L+4,R*2+4,10,1)
 for obj in [g,steel,cap,rub,bolts,end,vents,well]:obj.emit()
vault(court,'C • Palais Royal / food court',(0,15,28),90,40,20,0,16,14,True)
vault(arcade,'E • Clock wing toward Foley’s',(310,-1,20),0,136,7,4.75,34,12,False)


def roof(o,mat,x0,x1,y0,y1,h,holes=(),th=.55):
 xx=sorted(set([x0,x1]+[q for hole in holes for q in hole[:2]]))
 for l,r in zip(xx,xx[1:]):
  last=y0
  for a,d,m,n in sorted(holes,key=lambda h:h[2]):
   if l>=a and r<=d:
    if m>last:o.rect(mat,l,r,last,m,h-th,h)
    last=n
  if last<y1:o.rect(mat,l,r,last,y1,h-th,h)
outline=[(-401,-178),(-239,-178),(-239,-161),(-121,-161),(-121,-178),(401,-178),(401,161),(391,161),(391,281),(160,281),(160,260),(40,260),(40,240),(-40,240),(-40,260),(-380,260),(-380,181),(-401,181)]
body=Mesh(shell,'Perimeter • lease plan step trace')
for (x,y),(X,Y) in zip(outline,outline[1:]+outline[:1]):
 mid= ((x+X)/2,(y+Y)/2)
 body.bar(wall,(x,y,10),(X,Y,10),1,20)
 body.bar(edge,(x,y,20.14),(X,Y,20.14),1.14,.29)
 body.bar(stone,(x,y,.84),(X,Y,.84),1.18,1.68)
 v=V((X-x,Y-y,0));num=round(v.length/16)
 for i in range(1,num):
  u=V((x,y,0))+v*i/num;body.box(stone,u.x,u.y,10,1.22,1.22,19.8)
body.emit()
base=Mesh(shell,'Lower deck • open at both vaults')
roof(base,gravel,-401,401,-161,161,20,[(-40,40,-25,55),(242,378,-8,6),(-160,-80,-28,55),(-384,-368,-4,12),(-324,-302,-4,4),(-264,-240,-4,4),(-170,-152,-113,-50.5),(111.5,159,23.6,29.2),(121.5,159,-14.8,-9.2)])
roof(base,gravel,-160,-80,-28,-4.5,14.8)
roof(base,gravel,-160,-80,34.5,55,14.8)
roof(base,gravel,-162.5,-152,-113,-50.5,11.0,th=.4)
for a,d,m,n in [(-401,-239,-178,-161),(-121,401,-178,-161),(-401,-380,161,181),(-380,391,161,240),(-380,-40,240,260),(40,391,240,260),(160,391,260,281)]:
 roof(base,gravel,a,d,m,n,20)
base.emit()
deck=Mesh(terrace,'Court lantern • corrugated upstand')
roof(deck,gravel,-40,40,-25,55,28,[(-20,20,-5,35)])
ring(deck,ivory,0,15,23.85,80,80,7.7,.6)
ring(deck,edge,0,15,27.73,80.44,80.44,.54,.45)
for s in [-1,1]:
 for i in range(-39,40,2):
  deck.box(edge,i,15+s*40,23.75,.22,.25,7.47);deck.box(edge,s*40,i+15,23.75,.25,.22,7.47)
deck.emit()
def raised(n,x0,x1,y0,y1,h,base=20,C=terrace,m=ivory):
 o=Mesh(C,n);o.rect(m,x0,x1,y0,y1,base,h-.4);o.rect(gravel,x0,x1,y0,y1,h-.4,h)
 ring(o,edge,(x0+x1)/2,(y0+y1)/2,h-.22,x1-x0+.3,y1-y0+.3,.46,.22);return o
def raised_open(n,x0,x1,y0,y1,h,holes=(),base=20,C=terrace,m=ivory,w=.6):
 o=Mesh(C,n)
 ring(o,m,(x0+x1)/2,(y0+y1)/2,(base+h-.4)/2,x1-x0,y1-y0,h-.4-base,w)
 roof(o,gravel,x0,x1,y0,y1,h,holes,th=.4)
 ring(o,edge,(x0+x1)/2,(y0+y1)/2,h-.22,x1-x0+.3,y1-y0+.3,.46,.22);return o
raised_open('West • arcade roof',-346,-160,-20,20,25.6,[(-323,-303,-2.2,2.2),(-263,-241,-2.2,2.2)]).emit()
raised_open('West • end court',-400,-346,-59,55,25.65,[(-381,-371,-1.0,9.0)]).emit()
raised('Food court • lantern plinth',-39,39,84,162,24).emit()
raised('East • retail step',160,390,39,259,21.8).emit()
raised_open('East • cross court',108,162,-18,32,25,[(112,158.5,24.4,28.4),(122,158.5,-14.0,-10.0)]).emit()
raised('South • raised tenant roof',230,315,-152,-62,24).emit()
raised('South • rear block',-259,-185,-147,-87,24).emit()
# Longitudinal clerestory hall (West Court 2) with north and south window banks
cl=Mesh(terrace,'West court • north and south clerestory monitor')
cl.rect(gravel,-160.4,-79.6,-4.6,34.6,20.55,21.05)
ring(cl,edge,-120,15,20.92,81.1,39.5,.38,.28)
for x in [-160,-80]:
 cl.box(wall,x,15,17.9,.7,39.0,6.2)
for yy in [-4.5,34.5]:
 cl.box(wall,-120,yy,15.15,80.4,.55,.70)
 cl.box(wall,-120,yy,20.05,80.4,.55,1.50)
 cl.box(frame,-120,yy,15.52,80.2,.44,.14)
 cl.box(frame,-120,yy,19.28,80.2,.44,.14)
 for bx in [-160,-140,-120,-100,-80]:
  cl.box(wall,bx,yy,17.4,1.9,.65,3.85)
 for bay in range(4):
  x0=-160+bay*20+0.95;x1=-140+bay*20-0.95
  for p in range(5):
   px0=x0+(x1-x0)*p/5;px1=x0+(x1-x0)*(p+1)/5
   cl.poly(glass,[(px0,yy,15.58),(px1,yy,15.58),(px1,yy,19.22),(px0,yy,19.22)])
   if p>0:cl.box(frame,px0,yy,17.4,.14,.32,3.76)
cl.emit()
# Circular low pyramidal light visible next to central court
sky=Mesh(terrace,'Food court • polygonal lantern')
sky.cyl(frame,(0,116,24),(0,116,25),11.3,12)
for i in range(12):
 def pt(i):return (11*cos(i*pi/6),116+11*sin(i*pi/6),25)
 sky.poly(glass,[pt(i),pt(i+1),(0,116,28.7)]);sky.bar(edge,pt(i),pt(i+1),.21)
 sky.bar(edge,pt(i),(0,116,28.7),.2)
sky.emit()
strips=Mesh(terrace,'Low strip lights • west and crossing')
for x,y,h,l,w in [(-313,0,25.6,20.4,4.6),(-252,0,25.6,22.4,4.6),(135.25,26.4,25,46.8,4.4),(140.25,-12.0,25,36.8,4.4)]:
 ring(strips,frame,x,y,h+.22,l+.35,w+.35,.44,.25)
 ry=w/2
 for j in range(10):
  def f(i,u):return (u,y+ry*cos(i*pi/10),h+.42+1.65*sin(i*pi/10))
  strips.poly(glass,[f(j,x-l/2),f(j,x+l/2),f(j+1,x+l/2),f(j+1,x-l/2)])
  for i in range(round(l/5)+1):
   u=x-l/2+l*i/round(l/5);strips.bar(edge,f(j,u),f(j+1,u),.12)
 for s in (-1,1):
  u=x+s*l/2;pts=[f(j,u) for j in range(11)]
  strips.poly(glass,pts if s>0 else list(reversed(pts)))
# West Court 4 centered 2-bay divided ridge skylight over (-381..-371, -1..9)
cx4,cy4,h4=-376.0,4.0,25.65
ring(strips,frame,cx4,cy4,h4+.30,10.5,10.5,.60,.30)
strips.bar(edge,(cx4-5.1,cy4,h4+2.1),(cx4+5.1,cy4,h4+2.1),.22,.24)
for sx in (-5.0,0.0,5.0):
 for sy in (-5.0,5.0):
  strips.bar(edge,(cx4+sx,cy4+sy,h4+.55),(cx4+sx,cy4,h4+2.1),.18,.20)
for x0,x1 in [(cx4-5.0,cx4),(cx4,cx4+5.0)]:
 strips.poly(glass,[(x0,cy4-5.0,h4+.55),(x1,cy4-5.0,h4+.55),(x1,cy4,h4+2.1),(x0,cy4,h4+2.1)])
 strips.poly(glass,[(x1,cy4+5.0,h4+.55),(x0,cy4+5.0,h4+.55),(x0,cy4,h4+2.1),(x1,cy4,h4+2.1)])
for s in (-1,1):
 ux=cx4+s*5.0
 strips.poly(glass,[(ux,cy4-5.0,h4+.55),(ux,cy4+5.0,h4+.55),(ux,cy4,h4+2.1)][::s])
strips.emit()


def arches(C,n,xy,rot,run,count,material,height,radius,trim,depth,double=None):
 # local outward normal -Y, baseline through rear face
 root=group(C,n,(*xy,0),rot);o=Mesh(C,'Portal relief • '+n,root)
 pitch=run/count
 for i in range(count):
  if double!=None and i==double+1:continue
  width=pitch*(2 if i==double else 1);x=i*pitch
  r=min((width-2*trim)/2,radius);h=height-trim-r
  o.box(material,x+width/2,-depth/2,height-trim/2,width-.1,depth,trim)
  for s in [-1,1]:
   t=x if s==-1 else x+width
   o.box(material,t-s*(trim/2+.04),-depth/2,h/2,trim-.08,depth,h)
   for j in range(10):
    def corner(k):
     a=k*pi/20;return (t-s*(trim+r*(1-cos(a))),0,h+r*sin(a))
    p=corner(j);q=corner(j+1)
    o.prism(material,[(t,0,p[2]),p,q,(t,0,q[2])],(0,-depth,0))
 return o.emit()
# West anchor • north frontage and 20 repeated returns on the concourse side
w=raised('West • main store',-639,-401,-222,213,41,0,west,buff)
ring(w,wall,-520,-4.5,42,238,435,2,.9);w.emit()
arches(west,'North • antique centre',(-401,213),180,238,11,stone,43,3.9,1.86,3,2)
arches(west,'West • canopy elevation',(-639,213),-90,435,20,stone,43,3.9,1.86,3,15)
arches(west,'South • return',(-639,-222),0,238,11,stone,43,3.9,1.86,3)
arches(west,'East • mall elevation',(-401,-222),90,435,20,wall,43,3.9,1.86,2.7)
screen=Mesh(west,'South half • open equipment screen & braces')
for x in [-638,-402]:
 screen.box(stone,x,-124,49,1.4,196,12)
 for i in range(10):
  y=-221+21.75*i
  screen.box(wall,x,y,49,1.65,.21,12)
  screen.bar(frame,(x,y,53),(x+(10 if x<-500 else -10),y,41),.35)
screen.box(stone,-520,-221,49,237,1.5,12)
screen.box(stone,-520,-27,49,237,1.5,12);screen.emit()
ann=raised('Service annex • north-west',-708,-555,213,273,22,0,west,stone)
ann.rect(stone,-708,-639,100,213,0,21.5);ann.rect(gravel,-708,-639,100,213,21.5,22)
for i in range(14):
 ann.box(joint,-708+i*153/13,273.1,11,.72,.6,22)
 ann.box(joint,-708,100+i*173/13,11,.6,.72,22)
ann.emit()
# East anchor outline is inferred from partial site inset and footprint target
e=raised('Foley’s • main store',401,799,-194,162,43,0,east,brick)
e.box(patch,600,-16,43.01,396,354,.08)
for side in [-1,1]:
 for i in range(18):
  e.box(wall,401+(i+.5)*398/18,-16+178.05*side,26,20,.31,32)
 for i in range(16):
  if side==1:e.box(wall,600+199.05*side,162-(i+.5)*356/16,26,.31,20,32)
ring(e,edge,600,-16,43.5,398,356,1.2,.9);e.emit()
raised('Foley’s • central plant',545,666,-68,61,57,43,east,ivory).emit()
for label,pos,angle,run,num in [('North',(799,162),180,398,18),('East',(799,-194),90,356,16),('South',(401,-194),0,398,18)]:
 arches(east,label+' • brick arches',pos,angle,run,num,brick,43,9,2.1,2.15)
for label,x,y,angle in [('NE',735,162,180),('NW',459,162,180),('SE',748,-194,0),('S',552,-194,0),('E',799,-16,90)]:
 root=group(east,'Foley’s • '+label,(x,y,0),angle)
 rooflet=Mesh(east,'Entry portico • '+label,root)
 rooflet.box(brick,0,-12,41,60,24,4);rooflet.box(gravel,0,-12,43.05,58,22,.2)
 rooflet.box(shop,0,-2.4,7,36,.9,14)
 rooflet.box(stone,0,-9,14.5,40,15,1);rooflet.emit()
 arches(east,'Open bay • '+label,(x+30*cos(rad(angle+180))+24*sin(rad(angle)),y-30*sin(rad(angle))-24*cos(rad(angle))),angle,60,3,brick,42,8.5,1.7,2)
 for side in (-1,1):
  ox,oy=30*side,0 if side<0 else -24
  arches(east,label+' jamb '+str(side),(x+ox*cos(rad(angle))-oy*sin(rad(angle)),y+ox*sin(rad(angle))+oy*cos(rad(angle))),angle+side*90,24,1,brick,42,10,1.7,1.7)
# Store lettering and mall access points
def letters(c,parent,text,pos,size,material):
 d=b.data.curves.new(text,'FONT');d.body=text;d.size=size;d.align_x='CENTER';d.align_y='CENTER';d.extrude=.028;d.materials.append(material)
 o=b.data.objects.new(text,d);c.objects.link(o);o.parent=parent;o.location=pos;o.rotation_euler.x=pi/2
for num,x,y,angle in [('A',0,240,180),('B',259,-178,0),('C',-179,-161,0),('D',-380,200,-90)]:
 p=group(entry,'Entrance '+num,(x,y,0),angle);o=Mesh(entry,'Glazed lobby '+num,p)
 o.box(shop,0,-1.05,7,32,.77,14)
 for s in [-1,1]:
  o.box(wall,s*17,-6,10,3,12,20)
  o.box(edge,s*15.45,-6,10,.22,12,20)
 for i in range(9):o.box(frame,3.85*(i-4),-1.54,6.4,.17,.24,12.8)
 o.box(frame,0,-1.56,9,31,.24,.16)
 o.box(wall,0,-6,16.4,37,12,7.2);o.box(edge,0,-6,20.17,37.5,12.35,.34)
 o.box(red,0,-12.2,16,28,.71,3.5);o.box(shop,0,-12.53,16.3,28,.6,3.5)
 letters(entry,p,'Northwest Mall',(0,-12.87,16.3),3.05,ivory)
 for i,m in enumerate([wall,glass,red,sage,wall]):
  a=(i-2)*.51
  o.poly(m,[(0,-12.89,18),(3*sin(a-.23),-12.89,18+3*cos(a-.23)),(3.4*sin(a),-12.89,18+3.4*cos(a)),(3*sin(a+.23),-12.89,18+3*cos(a+.23))])
 o.emit()
for x,y,rot in [(-477,213,180),(-639,-135,-90)]:
 p=group(west,'Thompson’s • entry',(x,y,0),rot);o=Mesh(west,'Marquee',p)
 o.box(shop,0,-.8,5,35,1,10);o.box(stone,0,-7,11.6,55,14,2.5)
 o.box(gravel,0,-7,12.9,54,13,.16);o.box(copper,0,-.9,24.6,32,.6,15)
 o.box(wall,0,-1.28,24.6,31,.2,14)
 letters(west,p,'ANTIQUE',(0,-1.47,27),5.5,dark);letters(west,p,'CENTER OF TEXAS',(0,-1.47,22),2.65,dark)
 o.emit()


# Palais Royal • gable and roof step visible behind the lettering at 02:24–26
pr=raised('Palais Royal • roof below court',-40,40,-178,-25,22)
pr.box(stone,0,-178.6,11.4,80,1.3,22.8)
pr.box(shop,0,-179.5,6,45,1,12)
for i in range(-4,5):pr.box(frame,i*5,-180.1,6,.25,.4,12)
pr.box(ivory,0,-185,11.6,47,11,1.25)
for xx in [-21,-5,5,21]:pr.cyl(wall,(xx,-189,0),(xx,-189,11),.53)
pr.prism(wall,[(-24,-181,12),(24,-181,12),(24,-181,23),(10,-181,23),(0,-181,28),(-10,-181,23),(-24,-181,23)],(0,3,0))
pr.box(copper,0,-181.2,17.5,45,.5,8)
for a,d in zip([(-25,23),(-10,23),(0,28),(10,23)],[(-10,23),(0,28),(10,23),(25,23)]):pr.bar(ivory,(a[0],-181.5,a[1]),(d[0],-181.5,d[1]),1,1.1)
pr.emit()
letters(entry,None,'PALAIS ROYAL',(0,-181.55,17.5),5.5,joint)
# Roof service context, simplified rather than surveyed
mech=Mesh(plant,'Package units • representative roof clusters')
def hvac(x,y,z,scale):
 s=scale
 mech.box(patch,x,y,z+.045,11*s,8*s,.09)
 mech.box(dark,x,y,z+.33*s,8*s,5*s,.63*s)
 mech.box(frame,x,y,z+2*s,7.7*s,4.8*s,3.1*s)
 mech.box(edge,x,y,z+3.55*s,7.9*s,5*s,.19*s)
 for xx in [x-1.76*s,x+1.76*s]:
  mech.cyl(dark,(xx,y,z+3.6*s),(xx,y,z+3.74*s),1.46*s,20)
  mech.cyl(frame,(xx,y,z+3.71*s),(xx,y,z+3.82*s),.34*s,10)
  for j in range(4):
   t=pi*j/4
   mech.bar(frame,(xx-1.45*s*cos(t),y-1.45*s*sin(t),z+3.76*s),(xx+1.45*s*cos(t),y+1.45*s*sin(t),z+3.76*s),.075*s)
 for k in [-1,1]:
  mech.box(dark,x+3.86*s*k,y,z+2*s,.06*s,4.3*s,2.37*s)
  for j in range(5):mech.box(frame,x+3.92*s*k,y,z+(1+j*.48)*s,.12*s,4.3*s,.08*s)
  mech.box(edge,x-1.32*s,y+2.43*s*k,z+2*s,4.6*s,.13*s,2.73*s)
for (x,y,z,s) in [(-61,0,20,1.7),(-51,-5,20,1.2),(-10,68,20,1.35),(48,9,20,1.3),(210,4,20,1.1),(298,-32,20,1.35),(347,25,20,.99),(-53,-40,20,1.2),(-195,-45,20,1.3),(-200,90,20,1.15),(-317,202,20,1.2),(-101,196,20,1.3),(-518,-33,41,2.8),(-475,-50,41,2.7),(514,3,43,1.9),(677,5,43,2.4)]:hvac(x,y,z,s)
for x in range(-360,385,46):
 for y in [-126,-68,69,122,192,225]:
  if random.random()<.28:continue
  u=x+random.uniform(-11,11);v=y+random.uniform(-9,9)
  if (abs(u)<54 and v<175) or (-271<u<-171 and v<-81) or (218<u<327 and v<-54) or (-178<u<-144 and -122<v<-42) or (104<u<166 and -24<v<36):continue
  z=21.8 if u>160 and v>39 else 20
  if random.random()<.68:hvac(u,v,z,random.uniform(.65,1.48))
  else:
   mech.box(patch,u,v,z+.07,6,6,.14)
   mech.cyl(frame,(u,v,z),(u,v,z+2),.85)
   mech.cyl(edge,(u,v,z+1.94),(u,v,z+2.6),1.44)
mech.emit()
pipes=Mesh(plant,'Conduits & sleepers')
for start,stop,y in [(-398,152,74),(-395,-40,-49),(40,395,-49),(-374,155,179)]:
 for k in range(3):pipes.cyl(frame,(start,y+.34*k,20.54),(stop,y+.34*k,20.54),.12,8)
 for x in range(start,stop,12):pipes.box(dark,x,y+.4,20.22,.55,1.8,.44)
for x,y0,y1 in [(-344,76,179),(-180,-48,74),(-74,74,225),(60,-49,179),(193,-49,28),(335,-130,21)]:
 for k in range(2):pipes.cyl(frame,(x+.5*k,y0,20.68),(x+.5*k,y1,20.68),.12,8)
 for y in range(y0,y1,10):pipes.box(dark,x+.25,y,20.27,1.6,.6,.55)
pipes.emit()
# Equipment beside the court and scattered flashing on the deck
duct=Mesh(plant,'Court ducts & sheet flashings')
for s in [-1,1]:
 duct.box(frame,s*44,1,21.4,8,10,4.7)
 duct.box(edge,s*44,1,23.8,8.2,10.4,.17)
 for j in range(5):duct.box(dark,s*48.05,1,20+j*.69,.2,8,.26)
for x,y,z in [(-28,71,20),(154,-38,20),(-225,109,20),(-312,67,20),(184,96,21.8),(333,116,21.8),(-129,-90,20),(346,-21,20),(227,7,20)]:
 duct.box(patch,x,y,z+.02,11,8,.04)
 duct.box(frame,x,y,z+.31,7,5,.54)
 duct.box(edge,x,y,z+.65,7.41,5.38,.19)
duct.emit()
# Muted presentation base
land=Mesh(site,'Study base • indicative paving')
land.box(ground,0,0,-1.1,10000,10000,2)
for x,y,l,d in [(39,44,1620,494),(-514,0,294,475),(-637,219,180,143),(603,-15,465,426)]:
 land.box(plaza,x,y,-.05+len(land.f)*.0005,l,d,.084)
land.emit()
# Lighting and presentation
world=b.data.worlds.new('Daylight • sky reflection');S.world=world;world.use_nodes=True
nd=world.node_tree.nodes;L=world.node_tree.links.new
bg=nd.get('Background');bg.inputs[1].default_value=.32
tc=nd.new('ShaderNodeTexCoord');tc.location=(-930,0)
sep=nd.new('ShaderNodeSeparateXYZ');sep.location=(-720,0)
slope=nd.new('ShaderNodeMath');slope.operation='MULTIPLY_ADD';slope.inputs[1].default_value=-.5;slope.inputs[2].default_value=.5;slope.location=(-530,0)
grad=nd.new('ShaderNodeValToRGB');grad.location=(-310,0)
ramp=grad.color_ramp;ramp.elements[0].color=(.30,.32,.36,1);ramp.elements[1].color=(.26,.54,1.05,1)
for pos,c in [(.48,(.66,.74,.88,1)),(.501,(2.1,2.45,2.9,1)),(.62,(1.13,1.63,2.36,1))]:ramp.elements.new(pos).color=c
L(tc.outputs['Normal'],sep.inputs[0]);L(sep.outputs['Z'],slope.inputs[0]);L(slope.outputs[0],grad.inputs[0]);L(grad.outputs[0],bg.inputs[0])
sun=b.data.lights.new('Late morning','SUN');sun.energy=3.75;sun.angle=rad(4);sun.color=(1,.878,.71)
ob=b.data.objects.new('Sun',sun);cams.objects.link(ob);ob.location=(-350,-400,570);ob.rotation_euler=V((.85,.41,-.67)).to_track_quat('-Z','Y').to_euler()
def camera(n,pos,at,lens,ortho=False):
 ca=b.data.cameras.new(n);o=b.data.objects.new(n,ca);cams.objects.link(o);o.location=pos
 o.rotation_euler=(V(at)-V(pos)).to_track_quat('-Z','Y').to_euler()
 ca.clip_end=7000
 if ortho:ca.type='ORTHO';ca.ortho_scale=lens
 else:ca.lens=lens
 ca.passepartout_alpha=1;return o
views={
 'Exterior':camera('01  |  Full extent • south-west',(-1050,-1860,1530),(35,24,12),1700,True),
 'Court':camera('02  |  Court • south fan',(-68,-79,63),(0,15,36),50),
 'Arcade':camera('03  |  Clock wing • vented end',(193,-76,60),(287,0,24),45),
 'Roof-plan':camera('04  |  Top • plan north up',(40,28,1600),(40,28,0),1640,True),
 'Pair':camera('05  |  Along the mall',(-125,90,81),(48,6,25),40),
 'Inside':camera('06  |  Court looking up',(0,15,3),(0,15,28),18)
}
S.camera=views['Exterior']
for i,(key,cam) in enumerate(views.items()):S.timeline_markers.new(key,frame=i+1).camera=cam
S.frame_start=1;S.frame_end=6;S.frame_set(1)
S.render.resolution_x=1800;S.render.resolution_y=1012
for screen in b.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   sp=area.spaces.active;sp.clip_end=10000;sp.clip_start=.3;sp.overlay.show_overlays=False
   sp.shading.color_type='TEXTURE';sp.shading.light='STUDIO';sp.shading.show_cavity=True
   sp.shading.cavity_type='WORLD';sp.shading.show_specular_highlight=True
   sp.region_3d.view_distance=1120;sp.region_3d.view_location=(35,24,12);sp.region_3d.view_rotation=S.camera.rotation_euler.to_quaternion()
   sp.region_3d.view_perspective='ORTHO'
b.context.preferences.filepaths.save_version=0
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if 'draft' not in args:
 b.ops.wm.save_as_mainfile(filepath=str(P/'Exterior.blend'),compress=True)
for k in args:
 if k not in views:continue
 S.frame_set(list(views).index(k)+1);S.camera=views[k];S.render.filepath=str(P/(k+'.png'))
 if 'draft' in args:S.render.resolution_percentage=54;S.cycles.samples=4
 if k in ['Court','Arcade','Pair','Inside']:S.cycles.samples=20 if 'draft' not in args else 8
 S.render.resolution_x,S.render.resolution_y=((1500,1500) if k=='Inside' else (2000,930) if k=='Roof-plan' else (1800,1012))
 b.ops.render.render(write_still=True)
