"""Reopen the integrated project in Blender. Check movement, static cameras and plan.
Only the temporary in-memory test swings the two closed door pairs. Never saves a blend file.
"""
import bpy as b
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector as V, Matrix
import json,hashlib,numpy as np,math,sys,csv
from pathlib import Path
P=Path(__file__).resolve().parent
ROOT=P.parents[1]
SURVEY=ROOT/'plans'/'survey'
OUT=ROOT/'exports'
sys.path.insert(0,str(P))
from clearance import S,dg,lanes,check,furniture,lane
def byname(n):return next(o for o in S.objects if o.name.startswith(n))
def fingerprint():
 return hashlib.sha256(json.dumps([[a.name,[[curve.data_path,curve.array_index,[[*p.co,*p.handle_left,*p.handle_right,p.interpolation] for p in curve.keyframe_points]]for l in a.layers for strip in l.strips for bag in strip.channelbags for curve in bag.fcurves]] for a in b.data.actions],sort_keys=True).encode()).hexdigest()
assert S.get('View')=='Dining'
assert all(abs(s.unit_settings.scale_length-.3048)<1e-6 for s in b.data.scenes)
assert fingerprint()=='fc452d0975c0cfd7c719609697b782b3402ccf7a748bfc65ee5da4fd5b7c0cf4'
assert len(b.data.actions)==1
assert not b.data.libraries
assert not b.data.images and not b.data.sounds and not b.data.movieclips
assert not b.data.cache_files and not b.data.volumes
assert not any(c.background_images for c in b.data.cameras)
assert not any(s.sequence_editor and len(s.sequence_editor.strips_all) for s in b.data.scenes)
assert all(f.filepath=='<builtin>' for f in b.data.fonts)
assert not any(t.filepath for t in b.data.texts)
OUT.mkdir(exist_ok=True)
assert not [i for i in b.data.fonts if i.users and i.filepath!='<builtin>' and not i.packed_file]
assert not [i for i in b.data.objects if i.name.startswith(('Distant display • context','Inner food court • recessed','Food court • lantern plinth','Food court • polygonal'))]
# The one legacy tracking action is present only in the archived camera collection.
cameras={s['View']:s for s in b.data.scenes if s.get('View')}
plans={s['Cut']:s for s in b.data.scenes if s.get('Cut')}
sources=json.loads((SURVEY/'studies.json').read_text())['cameras']
assert len(cameras)==28 and len(plans)==2
for s in [*cameras.values(),*plans.values()]:
 assert not s.timeline_markers and not s.camera.animation_data
 assert s.camera.data.clip_end>500
 assert s.render.resolution_percentage==100
 assert all(not o.animation_data for o in s.objects)
 assert s.render.filepath.startswith('//stills/')
SITE_BEARING=float(S.get('MallBearingDeg',0.0))
SITE_MAT=Matrix.Rotation(math.radians(-SITE_BEARING),4,'Z')
INV_SITE=SITE_MAT.inverted()
lensError={}
for key,v in sources.items():
 sc=cameras[key];o=sc.camera
 w,h=v['wh'];f=v['f']
 assert (sc.render.resolution_x,sc.render.resolution_y)==(w,h)
 assert abs(o.data.lens-f*36/w)<.001
 assert np.linalg.norm(np.array(INV_SITE@o.matrix_world.translation)-v['center'])<.0001
 errors=[]
 for x,y in ((.1,.04),(.6,.7),(.81,.91),(.5,.5),(.25,.35)):
  # Pixel projection through Blender, including its portrait sensor fit.
  point=np.array(v['center'])+np.array(v['rotation']).T@np.array([(x-.5)*w/f,(y-.5)*h/f,1])*90
  r=world_to_camera_view(sc,o,SITE_MAT@V(point))
  errors.append(math.hypot((r.x-x)*w,(1-r.y-y)*h))
 lensError[key]=round(max(errors),6)
 assert max(errors)<.02,(key,errors)
print('Camera checks',len(sources),max(lensError.values()),'px maximum implementation error',flush=True)
print('Packed images',sum(bool(i.packed_file) for i in b.data.images),flush=True)
G=next(c for c in S.collection.children if c.name.startswith('G    PLAN'))
assert len([o for o in G.all_objects if o.name.startswith('Floor   /')])==96
# Reconcile the wall-only and integrated versions by original source segment.
records=list(csv.DictReader((SURVEY/'walls.csv').open()))
active={int(o['Plan no']) for o in G.all_objects if o.get('Plan no')}
def rowuse(r):
 if int(r['no']) in active:return 'Plan mesh' if r['kind'] not in ['Seam','Reference','Opening'] else 'Reference only'
 if r['kind']=='Boundary':return 'Exterior shell'
 if r['zone'] in ['A','C','B']:return 'Entrance '+r['zone']
 if r['zone'] in ['North','Food']:return 'Food court'
 return 'Center court'
assert len(records)==538
print('Plan',len(active),'retained IDs',len(records)-len(active),'rebuilt',flush=True)
# Existing roof lights. The east arcade must be open all the way through.
lights={o.parent.name[:1]:len(o.data.polygons) for o in S.objects if o.name.startswith('01 | Individual lights')}
assert lights=={'C':422,'E':544},lights
assert len(byname('Rotunda   /   12 sector').data.polygons)==24
def ray(p,d,length):
 ok,hit,n,idx,o,m=S.ray_cast(dg,SITE_MAT@V(p),(SITE_MAT.to_3x3()@V(d)).normalized(),distance=length)
 return (o.name if ok else '',np.array(INV_SITE@hit))
# Marquee from center court. Sample the first O, through its opening to
# the lavender plaque, then the bare panel between FOOD and COURT.
for x,part,depth in [(-2.30,'THE FOOD COURT',53.392),(-1.79,'lavender squares',53.745),
                     (1.99,'satin panel',53.785)]:
 name,p=ray((x,51,13.98),(0,1,0),4)
 assert name.startswith('Marquee • '+part) and abs(p[1]-depth)<.01,(x,name,p)
letters=byname('Marquee • THE FOOD COURT')
assert abs(letters.dimensions.y-.289)<.01
assert all(f.area>0 for f in letters.data.polygons)
roof=[]
for x,y,z0,expect in [(1,16,4,45.75),(22,7,4,20.75),(310.95,-.8,4,32.2),
                       (-2,120.6,6,23.87),(4,117.25,6,23.20),(2.15,121,6,24.10),(4,126.5,6,21.72),(0,127.25,6,21.75)]:
 name,p=ray((x,y,z0),(0,0,1),75)
 assert abs(p[2]-expect)<.25,(x,y,name,p)
 if 100<y<130:assert '12 sector glazing' in name
 roof.append(dict(x=x,y=y,z=round(float(p[2]),4),object=name))
# Calibrated concourse ceilings and open skylight/clerestory shafts.
concourse_ceilings=[]
for label_z,x,y,z0,expect,tol,need in [
 ('Food approach tray',.5,76.,4,11.00,.15,''),
 ('Entrance A smooth tray',.5,185.,4,11.90,.15,''),
 ('West Court 2 ceiling',-112.1,15.,4,20.25,.20,''),
 ('West Court 2 side aisle',-110.,-10.,4,10.41,.15,''),
 ('West Gallery smooth ceiling',-280.,5.,4,14.25,.15,''),
 ('West Gallery Well 1 skylight',-313.,0.,4,27.67,.35,'Low strip lights'),
 ('West Gallery Well 2 skylight',-252.,0.,4,27.67,.35,'Low strip lights'),
 ('West Court 4 ceiling',-362.,16.,4,18.00,.20,''),
 ('West Court 4 fountain skylight',-378.5,2.,4,26.95,.65,'Low strip lights'),
 ('Entrance D ceiling',-390.,90.,4,10.60,.15,''),
 ('Entrance C south corridor',-179.4,-140.,4,11.00,.15,''),
 ('Entrance C Court 3 high hall',-179.4,-82.,4,17.00,.20,''),
 ('Entrance C east sloped skylight',-166.,-82.,11.5,13.95,.35,'Stepped ceiling'),
 ('East Court 6 ceiling',134.5,11.5,4,16.25,.20,''),
 ('East Court 6 north strip skylight',135.,26.4,4,27.07,.35,'Low strip lights'),
 ('East Court 6 south strip skylight',140.,-12.,4,27.07,.35,'Low strip lights'),
 ('Entrance B south bay',260.,-145.,4,10.70,.15,''),
 ('Entrance B raised middle bay',260.,-90.,4,14.00,.15,''),
 ('Entrance B north bay',260.,-40.,4,10.35,.15,''),
]:
 name,p=ray((x,y,z0),(0,0,1),55)
 assert abs(p[2]-expect)<tol,(label_z,x,y,name,p,expect)
 if need:assert need in name,(label_z,name,need)
 concourse_ceilings.append(dict(zone=label_z,x=x,y=y,z=round(float(p[2]),4),object=name))
# West Court 2 south clerestory glazing opens to exterior sky at Y=-4.5, Z=17.4.
cl_name,cl_p=ray((-110.,15.,17.4),(0,-1,0),40)
assert 'clerestory monitor' in cl_name and abs(cl_p[1]-(-4.5))<.35,(cl_name,cl_p)
print('Concourse ceiling checks',len(concourse_ceilings),'zones + clerestory verified',flush=True)
for k in range(12):
 t=(k+1)*math.pi/6
 for r in (2.2,6.4,7.91):
  x=.5+r*math.cos(t);y=119.625+r*math.sin(t)
  name,p=ray((x,y,6),(0,0,1),55)
  assert '12 sector glazing' in name,(x,y,name,p)
  assert abs(p[2]-(25.-r*3.75/8.8))<.005
for k,center in {'A':(.5,233.625),'B':(260.5,-179.125),'C':(-179.375,-161.04501)}.items():
 assert np.max(np.abs(np.array((INV_SITE@byname(k+'    /    Threshold datum').matrix_world.translation)[:2])-center))<.0001
 pivots=[o for o in S.objects if o.name.startswith(k+'    /    Door ') and 'pivot' in o.name]
 assert len(pivots)==4
 for o in pivots:
  assert abs(o.rotation_euler.z-math.radians(o['Photograph angle']))<1e-5
n0,p0=ray((1.96,34,5),(0,1,0),204)
assert n0.startswith('A    /    Door') and abs(p0[1]-233.67)<.04,(n0,p0)
print('First visible surface towards A',n0,p0,flush=True)
assert not check(lanes)
seats,issues=furniture()
assert seats==180 and not issues

# Ground samples include both sides of each walk strip and the bend centers.
samples=[]
for k,(width,path) in lanes.items():
 for a,d in lane(width,path):
  xx=np.linspace(a[0]+.036,d[0]-.036,1+math.ceil((d[0]-a[0])/.97))
  yy=np.linspace(a[1]+.036,d[1]-.036,1+math.ceil((d[1]-a[1])/.97))
  for x in xx:
   for y in yy:
    name,p=ray((x,y,.098),(0,0,-1),.26)
    assert name and -.075<=p[2]<.098,(k,x,y,name,p)
    samples.append(float(p[2]))
print('Ground',len(samples),min(samples),max(samples),flush=True)
# Swing A and C temporarily. There is no playback and no scene change is saved.
theta={}
for k in 'AC':
 for j in [1,2]:
  q=byname(k+'    /    Door %d   /   pivot'%j)
  theta[q]=q.rotation_euler.z;q.rotation_euler.z=math.radians(-90 if j==1 else 90)
b.context.view_layer.update()
temp={'A open':(4.,[(3.375,266.45),(3.375,222.25)]),'C open':(4.,[(-182.47,-175.75),(-182.47,-148.75)])}
try:
 assert not check(temp)
finally:
 for q,z in theta.items():q.rotation_euler.z=z
 b.context.view_layer.update()
assert fingerprint()=='fc452d0975c0cfd7c719609697b782b3402ccf7a748bfc65ee5da4fd5b7c0cf4'
assert ray((1.96,34,5),(0,1,0),204)[0]==n0
report={'scale_m_per_unit':.3048,'routes_ft':lanes,'test_open_ft':temp,'z_range_ft':[.10,6.66667],
 'obstructions':0,'sections':sum(len(p)-1 for w,p in lanes.values()),'floor_samples':len(samples),
 'floor_range_ft':[round(min(samples),4),round(max(samples),4)],'furniture_checked':seats,
 'from_court':dict(start=[1.96,34,5],hit=np.round(p0,4).tolist(),object=n0),
 'roof':roof,'sector_checks':36,'static_cameras':len(cameras),'plan_cameras':len(plans),
 'projection_roundtrip_px':lensError,'packed_images':sum(bool(i.packed_file) for i in b.data.images),
 'prior_action_digest':fingerprint(),'retained_ids':len(active),'rebuilt_ids':len(records)-len(active)}
(OUT/'clearances.json').write_text(json.dumps(report,indent=1))
with (OUT/'integration.csv').open('w') as file:
 w=csv.DictWriter(file,fieldnames=list(records[0])+['integrated_as'],lineterminator='\n')
 w.writeheader()
 for r in records:w.writerow(dict(**r,integrated_as=rowuse(r)))
print('Passed',len(b.data.scenes),'scenes and',len(S.objects),'objects in the default view.',flush=True)
