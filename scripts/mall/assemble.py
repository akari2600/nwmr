"""Assemble the separate master in one Blender process. Never save to the source files."""
import bpy as b, sys, json, random, bmesh, os
from pathlib import Path
P=Path(__file__).resolve().parent
ROOT=P.parents[1]
SURVEY=ROOT/'plans'/'survey'
OUT=ROOT/'exports'
sys.path.insert(0,str(P))
from parts import *
from layout import units, controls
S=b.context.scene
source=OUT/'Center Court.blend'
assert Path(b.data.filepath).resolve()==source.resolve(),source
assert abs(S.unit_settings.scale_length-.3048)<1e-5
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
draft='draft' in args
temporary=OUT
cfg=json.loads((SURVEY/'studies.json').read_text())
def top(prefix):return next(c for c in S.collection.children if c.name.startswith(prefix))
def new(n,parent=None):
 c=b.data.collections.new(n); (parent or S.collection).children.link(c);return c
def ob(n,subset=None):
 return next(o for o in (subset.all_objects if subset else S.objects) if o.name.startswith(n))
def M(n):return next(o for o in b.data.materials if o.name.startswith(n))
def delete_tree(o):
 for sub in list(o.children):delete_tree(sub)
 drop(o)
def remove_faces(o,fn):
 # Only whole disconnected solids are trimmed. No changes to the retained parts.
 bm=bmesh.new();bm.from_mesh(o.data);bm.verts.index_update()
 vs=[v for v in bm.verts if fn(v)]
 if vs:bmesh.ops.delete(bm,geom=vs,context='VERTS')
 bm.to_mesh(o.data);bm.free();o.data.update()
def module(name):
 print('Start',name,flush=True)
 src=P/(name+'.py')
 exec(compile(src.read_text(),str(src),'exec'),globals())
court=top('A    CENTER')
site=top('B    SURROUNDINGS')
main=new('H    FOOD COURT    /    Continuous north concourse')
arcade=new('01   Plan, finishes & shopfronts',main)
oculus=new('02   Circular skylight & light well',main)
north=new('03   North gallery and ceiling',main)
hlight=new('04   Food court lighting',main)
exits=new('I    ENTRANCES    /    C   B   A')
portals={k:new(k+'    '+name,exits) for k,name in [('C','Southwest   /   Old Navy'),('B','Southeast   /   optical'),('A','North   /   food court')]}
fills={k:new('Porch & gallery lights '+k,portals[k]) for k in 'CBA'}
street=new('J    INTERIOR    /    Gallery extensions & refinements')
optic=new('K    VIEWS    /    Fixed camera matches')
# All materials are local data. The three roof lights share the original transmission control.
glass=M('GLASS')
shop=M('Court   /   shop windows')
def cmat(n):return M('Court   /   '+n)
cream=cmat('warm ceiling');tilem=cmat('ivory glazed');trim=cmat('lower cornice')
pale=cmat('eggshell');brass=cmat('satin brass');slate=cmat('patinated')
metal=cmat('aluminum');wood=cmat('satin maple');black=cmat('espresso')
maroon=cmat('cabernet');jade=cmat('celadon');teal=cmat('deep teal')
lampmat=cmat('recessed');pearl=cmat('fascia');dark=cmat('unlit shop');white=cmat('lit lettering')
brown=cmat('brown floor');rope=cmat('black barrier');soil=M('Stage   /   topsoil');iron=cmat('black metal')
gate=cmat('shop gate');rear=cmat('reveals')
border=mat('Hall   /   sage trim','326258',.18,.43)
onyx=mat('Hall   /   polished black return','19181e',.29,.19)
chrome=mat('Doors   /   polished chrome','bcb9ad',.89,.21)
nickel=mat('Doors   /   clear anodized trim','aca9a0',.74,.26)
silver=mat('Doors   /   white aluminum','d8d6cd',.35,.25)
darkmetal=mat('Doors   /   bronze aluminum','322d2a',.61,.29)
warmwall=mat('Portal   /   satin metallic stucco','bfae8f',.08,.57,('ccbd9f',1.28))
coolwall=mat('Portal   /   porcelain finish','bcbaba',.15,.51,('c9c8c4',1.15))
rust=mat('Portal   /   red folded steel','842622',.21,.45,('962f26',.47))
seam=mat('Portal   /   panel joints','615a58',.1,.65)
backer=mat('Sign   /   red return','af372d',.21,.39)
signface=mat('Sign   /   charcoal enamel','44404b',.35,.28)
signedge=mat('Sign   /   bronze lip','c19559',.46,.28)
lens=glow('Sign   /   ivory face','fff8e8',1.6)
halogen=glow('Hall   /   filament lamps','ffdda9',7.0)
soft=glow('Hall   /   milky fluorescent','fff3d8',3.8)
chalk=mat('Hall   /   white fascia','e8e0d2',.05,.61)
deep=mat('Hall   /   shadowed service wall','373332',.1,.8)
marble=mat('Hall   /   buff terrazzo','d2c0a7',0,.22,('dfd1ba',1.45))
quarry=mat('Hall   /   light grout','a8987e',0,.76)
leaf=[M('Planting   /   '+str(i)) for i in range(6)]
def light(c,n,p,power,d=1,col=(1,.84,.63),aim=None,span=None,parent=None,spot=0,gloss=False):
 la=b.data.lights.new(n,'SPOT' if spot else 'AREA' if aim else 'POINT')
 la.color=col;la.energy=power
 if aim and not spot:
  la.shape='DISK';la.size=d
  if span:la.shape='RECTANGLE';la.size_y=span
  if hasattr(la,'spread'):la.spread=rad(151)
 else:
  la.shadow_soft_size=d
  if spot:la.spot_size=rad(spot);la.spot_blend=.72
 o=link(c,n,la,p,parent)
 o.visible_glossy=gloss
 if aim:o.rotation_euler=(V(aim)-V(p)).to_track_quat('-Z','Y').to_euler()
 return o
def ringxy(o,m,x,y,z,r,t,h,segments=64):
 for i in range(segments):
  def pt(j,a):return (x+a*cos(j*math.tau/segments),y+a*sin(j*math.tau/segments),z)
  o.prism(m,[pt(i,r),pt(i+1,r),pt(i+1,r+t),pt(i,r+t)],(0,0,h))
def gridgate(e,x,y,w,h=9.92,base=.17,c=gate):
 for z in np.arange(base+.2,h,.226):e.box(c,x,y,z,w,.063,.039)
 for i in range(1,round(w/.575)):
  u=x+w*(i/round(w/.575)-.5)
  e.box(c,u,y+.035,(h+base)/2,.022,.044,h-base)
 e.box(c,x,y,base+.055,w,.13,.135)
def down(o,x,y,z,r=.34,m=lampmat):
 for ma,rr,dz in [(nickel,r+.062,.028),(iron,r+.018,.052),(m,r,.061)]:
  tube(o,ma,(x,y,z-dz),(x,y,z-.002),rr,24)
def logo(o,x,y,z,w,h,back,colors,flip=False):
 # Five folded petals traced in normalized coordinates from the supplied A sign.
 p=[(0,58),(33,47),(41,14),(74,23),(99,0),(123,23),(156,14),(165,47),(198,58),(187,99),(108,121),(91,121),(10,98)]
 mid=(99,115)
 def to(q,depth):return (x+(q[0]-99)*w/198*(-1 if flip else 1),y+depth,z+(61-q[1])*h/121)
 for i in range(len(p)):
  a,d=p[i],p[(i+1)%len(p)]
  o.prism(back,[to(a,0),to(d,0),to(mid,0)],(0,.052,0))
 parts=[[(10,63),(34,54),(88,110),(16,93)],[(42,50),(48,25),(72,32),(94,110)],[(82,29),(99,12),(116,29),(99,109)],[(124,32),(151,24),(158,50),(104,110)],[(164,55),(188,63),(182,93),(111,110)]]
 for m,poly in zip(colors,parts):o.prism(m,[to(v,-.018) for v in poly],(0,.019,0))
def tlabel(c,s,p,w,h,m,font='Arial Bold',ang=0,dep=.033,pr=None,tracking=1.,thicken=0):
 o=label(c,s,p,w,h,m,font,ang,dep,pr,tracking)
 if thicken:o.data.offset=thicken
 return o
module('optics')
module('structure')
module('rotunda')
module('portals')
for c in [exits,main,street]:bake_letters(c)
# All added lettering is now polygonal. Do not retain paths to unneeded system fonts.
for font in list(b.data.fonts):
 if font.filepath.startswith('/System/Library/Fonts/') and not any(q.type=='FONT' and font in (q.data.font,q.data.font_bold,q.data.font_italic,q.data.font_bold_italic) for q in b.data.objects):
  b.data.fonts.remove(font,do_unlink=True)
module('views')
module('site')
if not draft:
 b.ops.wm.save_as_mainfile(filepath=str(OUT/'Northwest Mall.blend'),compress=True)
