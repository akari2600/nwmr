"""Test axis-aligned pedestrian volumes against evaluated Blender triangles.
Coordinates and distances are feet in mall space. This is a check of the model.
"""
import bpy as b,numpy as np,math,sys,json
from mathutils import Matrix, Vector as V
from pathlib import Path
S=b.context.scene
P=Path(__file__).resolve().parent
dg=b.context.evaluated_depsgraph_get()
def inv_site_matrix():
 return Matrix.Rotation(math.radians(float(S.get('MallBearingDeg',0.0))),4,'Z')
def faces(bounds):
 # Transform after bevels, door rotations, and parenting. Exclude guide linework.
 lower,upper=np.array(bounds)
 inv=inv_site_matrix()
 for orig in S.objects:
  if orig.type!='MESH' or orig.hide_render or not orig.visible_get():continue
  o=orig.evaluated_get(dg)
  m=np.array(inv@o.matrix_world)
  def world(p):return np.array(p)@m[:3,:3].T+m[:3,3]
  box=world(o.bound_box)
  if np.any(box.min(0)>upper) or np.any(box.max(0)<lower):continue
  me=o.data
  verts=np.empty(3*len(me.vertices),np.float32)
  me.vertices.foreach_get('co',verts)
  v=world(verts.reshape(-1,3))
  ids=np.empty(len(me.loop_triangles)*3,np.int32)
  me.loop_triangles.foreach_get('vertices',ids)
  if len(ids):
   tri=v[ids.reshape(-1,3)]
   yield orig.name,tri
def intersects(tri,a,d):
 # Three AABB normals, triangle normal, and nine edge–box cross products.
 a,d=np.array(a),np.array(d)
 ok=((tri.min(1)<=d)&(tri.max(1)>=a)).all(1)
 if not ok.any():return False
 tri=tri[ok]-(a+d)*.5
 radius=(d-a)*.5
 edges=tri-np.roll(tri,1,axis=1)
 normals=[np.cross(edges[:,0],edges[:,1])]
 normals.extend(np.cross(edges[:,j],u) for j in range(3) for u in np.eye(3))
 axes=np.stack(normals,axis=1)
 r=abs(axes)@radius+1e-9
 q=tri@axes.transpose(0,2,1)
 return ((q.min(1)<=r)&(q.max(1)>=-r)).all(1).any()
def lane(width,points):
 rs=[]
 for p,q in zip(points,points[1:]):
  a,d=np.minimum(p,q).copy().astype(float),np.maximum(p,q).copy().astype(float)
  assert np.sum(d>a)==1
  j=int(np.argmin(d-a))
  d[j]+=width/2;a[j]-=width/2
  # Maintain the width at bends, stopping flush at the endpoints.
  if p!=points[0]:
   if p[1-j]<q[1-j]:a[1-j]-=width/2
   else:d[1-j]+=width/2
  if q!=points[-1]:
   if p[1-j]<q[1-j]:d[1-j]+=width/2
   else:a[1-j]-=width/2
  rs.append(([*a,.10],[*d,6.66667]))
 return rs
def check(lanes):
 segs=[(k,i,lo,hi) for k,(w,pts) in lanes.items() for i,(lo,hi) in enumerate(lane(w,pts))]
 lows=np.array([s[2] for s in segs]);highs=np.array([s[3] for s in segs])
 issues=[]
 for name,t in faces([lows.min(0),highs.max(0)]):
  hits=((t.min((0,1))<=highs)&(t.max((0,1))>=lows)).all(1)
  for idx in np.where(hits)[0]:
   k,i,lo,hi=segs[idx]
   if intersects(t,lo,hi):issues.append([k,i,name])
 print('Tested',len(segs),'pedestrian volumes. Intersections',len(issues),issues[:15],flush=True)
 return issues
def dump(path):
 pts=[];items=[]
 for name,t in faces([[-105,-25,.1],[120,144,6.667]]):
  mask=(t.max(1)[:,2]>=.1)&(t.min(1)[:,2]<=6.667)
  if mask.any():pts.append(t[mask]);items.append(name)
 np.savez_compressed(path,xyz=np.concatenate(pts).astype('f'),labels=items,lengths=[len(t) for t in pts])
if __name__=='__main__' and '--map' in sys.argv:dump(sys.argv[-1])


# The continuous northeast path bends behind the stage. Leave space between
# the doorway and the test start for the visible pull handles on closed doors.
lanes={
 'A':(6.,[(.5,233.21),(.5,33.6)]),
 'C':(6.,[(-179.375,-160.6),(-179.375,-3.)]),
 'B':(3.,[(264.45,-186.6),(264.45,0.)]),
 'B hall':(5.,[(265.65,-178.5),(265.65,0.)]),
 'West':(5.,[(-392,-10.55),(-25.5,-10.55)]),
 'South':(5.,[(-30.,-10.55),(31.25,-10.55),(31.25,8.),(47,8.)]),
 'East':(4.,[(39.,8.),(147.,8.),(147.,-.965),(392.,-.965)]),
 'A to west':(3.,[(.5,36.5),(-17.06,36.5),(-17.06,40.87),(-26.55,40.87),(-26.55,39.41),(-34.8,39.41),(-34.8,-10.54)]),
 'A to east':(3.,[(.5,36.5),(14.51,36.5),(14.51,40.84),(22.11,40.84),(22.11,37.86),(33.76,37.86),(33.76,8.),(45.,8.)])
}
if __name__=='__main__' and '--lanes' in sys.argv:check(lanes)

def furniture():
 # Look for seat or table clipping through nearby construction and waste bins.
 from mathutils.bvhtree import BVHTree
 inv=inv_site_matrix()
 cache={};objects=[]
 for o in S.objects:
  if o.type!='MESH' or o.hide_render or not o.visible_get():continue
  ev=o.evaluated_get(dg)
  mw=inv@ev.matrix_world
  bounds=np.array([mw@V(corner) for corner in ev.bound_box])
  a,d=bounds.min(0),bounds.max(0)
  if a[2]>3.52 or d[2]<.1 or min(d[0],41)<max(a[0],-41) or min(d[1],141)<max(a[1],-8):continue
  seat=o.name.startswith(('Table •','Dining chair'))
  objects.append((seat,o,a,d))
 def surface(o):
  if o.name not in cache:
   ev=o.evaluated_get(dg);me=ev.data;mw=inv@ev.matrix_world
   cache[o.name]=BVHTree.FromPolygons([mw@p.co for p in me.vertices],[list(f.vertices) for f in me.polygons])
  return cache[o.name]
 seats=0;over=[]
 for i,(seat,o,a,d) in enumerate(objects):
  if not seat:continue
  seats+=1
  for j,(seat2,o2,a2,d2) in enumerate(objects):
   if seat2 and (i>=j or o.parent==o2.parent):continue
   if (a<d2).all() and (d>a2).all() and surface(o).overlap(surface(o2)):
    over.append((o.parent.name,o.name,o2.name))
 print('Seating checks',seats,len(over),'contacts',over[:8],flush=True)
 return seats,over
if __name__=='__main__' and '--seats' in sys.argv:furniture()
