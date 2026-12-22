"""Static architectural components. Reuse the center court's mesh construction conventions."""
from pathlib import Path
import bpy as b, math, numpy as np
from math import cos,sin,pi,radians as rad
from mathutils import Vector as V, Matrix
def drop(o):b.data.objects.remove(o,do_unlink=True)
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
 if font=='Optima':file=Path('/System/Library/Fonts/Optima.ttc')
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
def bake_letters(C):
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
