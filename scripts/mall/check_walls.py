"""Fresh Blender process. Check saved mesh positions against both SVGs."""
from pathlib import Path
import bpy as b,sys,math,collections
from mathutils import Vector as V
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
from layout import units, schedule, controls
s=b.context.scene;dg=b.context.evaluated_depsgraph_get()
assert abs(s.unit_settings.scale_length-.3048)<1e-6
obs=collections.defaultdict(list)
for o in s.objects:
 if 'Plan no' in o:obs[o['Plan no']].append(o)
stats=collections.Counter()
assert len(obs)==538
maxerr=0.
for r in schedule():
 os=obs[r['no']]
 assert len(os)==1+(r['kind']=='Front' and r['ft']>4)
 a,bend=V((r['x1'],r['y1'],0)),V((r['x2'],r['y2'],0))
 for o in os:
  assert o['Plan source']==r['source'] and o['Plan part']==r['part'] and o['Plan units']==r['units']
  if r['kind'] in ('Reference','Opening'):
   assert not len(o.data.polygons) and o.hide_render
   assert (o.data.vertices[0].co-a).length<.001
   continue
  assert len(o.data.polygons)>0
  if o['Interpretation']=='Glazing proxy':continue
  v=[o.matrix_world@q.co for q in o.data.vertices[:8]]
  c=sum((v[j] for j in (0,3)),V((0,0,0)))/2
  d=sum((v[j] for j in (1,2)),V((0,0,0)))/2
  maxerr=max(maxerr,(c-a).xy.length,(d-bend).xy.length)
  assert abs(max(v0.z for v0 in v)-12)<.001
 stats[r['kind']]+=1
assert maxerr<.001 and stats['Partition']==332 and stats['Opening']==3
for name,pts in units.items():
 if name.startswith('K-'):continue
 o=s.objects['Floor   /   '+name];vl=o.data.vertices
 assert len(vl)==2*len(pts)
 for xy in pts:
  assert min((v.co.xy-V(xy)).length for v in vl)<.001
def clear(a,end):
 ray=V(end)-V(a)
 hit,p,n,i,o,m=s.ray_cast(dg,V(a),ray.normalized(),distance=ray.length)
 assert not hit,(a,end,tuple(p),o and o.name)
for z in [1.,5.,9.5]:
 for y in [2,7,12]:clear((-399,y,z),(399,y,z))
 for x in [-4,0,4]:clear((x,15,z),(x,242,z))
 for key,(west,east,lo,hi) in controls().items():
  for x in [west+.5,(west+east)/2,east-.5]:clear((x,0,z),(x,-189,z))
for key,(w,e,y0,y1) in controls().items():
 print('Passage',key,w,e,e-w)
print('Verified',stats, '96 floors and 36 unobstructed rays. Maximum end error (ft)',maxerr)
assert not b.data.actions
