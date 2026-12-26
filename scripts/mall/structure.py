"""Integrate lease geometry and replace temporary walls only in the combined copy."""
# Open the original skin at the two south doors and the food court entrance.
# Source facade members are disconnected rectangular solids, including cap and base.
def open_shell():
 old=ob('Perimeter • lease')
 m=old.data
 assert len(m.vertices)%8==0 and len(m.polygons)==len(m.vertices)//8*6
 o=Mesh(old.users_collection[0],'Perimeter  /  open at entrance A, B, C and D')
 apertures=[(-179.375,-161.,9.75),(260.5,-178.,9.75),(.5,240.,12.984),(-389.9375,181.,6.0)]
 for j in range(len(m.vertices)//8):
  xyz=np.array([m.vertices[j*8+i].co for i in range(8)])
  mat0=m.materials[m.polygons[j*6].material_index]
  x,y,z=xyz.min(axis=0);X,Y,Z=xyz.max(axis=0)
  ranges=[(x,X)]
  for a,v,w in apertures:
   if not (y-.01<=v<=Y+.01):continue
   ranges=[(lo,hi) for l,r in ranges for lo,hi in [(l,min(r,a-w)),(max(l,a+w),r)] if hi>lo+.005]
  for a,d in ranges:o.rect(mat0,a,d,y,Y,z,Z)
 o.emit();drop(old)
 for k in 'ABCD':delete_tree(b.data.objects['Entrance '+k])
open_shell()
# The lower roof, formerly solid under the circular lantern, is now open through
# the full assembly. All concourse skylights and clerestories open to the sky.
old=ob('Lower deck')
gravel=old.data.materials[0]
base=Mesh(old.users_collection[0],'Lower deck  /  court, arcade, skylights and clerestories open')
# Lower service roof inside the north parapet, between the west and east roof terraces.
roof(base,gravel,-401,401,-161,161,20,[(-40,40,-25,55),(242,378,-8,6),(-160,160,55,161),(-160,-80,-28,55),(-384,-368,-4,12),(-324,-302,-4,4),(-264,-240,-4,4),(-170,-152,-113,-50.5),(111.5,159,23.6,29.2),(121.5,159,-14.8,-9.2)])
roof(base,gravel,-160,160,55,240,16,[(-21.5,22.5,96.875,142.375)])
# Recessed 14.8 ft service light pockets flanking West Court 2's N & S clerestory windows.
roof(base,gravel,-160,-80,-28,-4.5,14.8)
roof(base,gravel,-160,-80,34.5,55,14.8)
base.box(silver,-120.,-28.,17.4,80.4,.4,5.2)
for x in (-160.,-80.):
 base.box(silver,x,-16.25,17.4,.4,23.9,5.2)
 base.box(silver,x,44.75,17.4,.4,20.9,5.2)
base.box(silver,-120.,55.,15.4,80.4,.4,1.2)
# Recessed 11.0 ft service pocket beside Entrance C's east sloped clerestory skylight.
roof(base,gravel,-162.5,-152,-113,-50.5,11.0,th=.4)
base.box(silver,-152.,-81.75,15.5,.4,62.9,9.0)
for y in (-113.,-50.5):
 base.box(silver,-161.,y,15.5,18.4,.4,9.0)
for sgn in (-1,1):
 base.box(silver,sgn*160.,157.47,17.91,.409,204.99,4.139)
 base.box(silver,sgn*100.,55.07,17.92,120.,.323,4.159)
 base.box(gravel,sgn*100.,250,15.725,120.,20.,.55)
base.box(pale,0,54.944,17.982,80.,.334,4.119)
for a,d,m,n in [(-401,-239,-178,-161),(-121,401,-178,-161),(-401,-380,161,181),(-380,-160,161,260),(160,391,161,260),(160,391,260,281)]:
 roof(base,gravel,a,d,m,n,20)
base.emit();drop(old)
for name in ('Food court • polygonal','Food court • lantern plinth','Inner food court • recessed','Food stalls • soffit','Distant display • context','Distant hall • soft blue','Food court wash'):
 drop(ob(name))
# Reposition legacy low-height gallery fill lights inside the raised West Court 2 and East Court 6 halls.
for o in list(court.all_objects):
 if o.type=='LIGHT' and o.name.startswith(('Gallery pool','Corridor fill','Gallery • kiosk fill','Corridor • recess','Gallery • back wall')):
  x,y,z=o.location
  if -160<x<-80 and -5<y<35:
   o.location.z=15.6;o.data.energy*=.55
  elif 110<x<160.5:
   o.location.z=12.4;o.data.energy*=.55
# Remove the two temporary end walls occluding the long gallery.
remove_faces(ob('Sightline limits'),lambda v:v.index<16)
for o in list(court.all_objects):
 if o.name.startswith('SVG •') and 'demising' in o.name:drop(o)
for o in [q for q in court.all_objects if q.type=='EMPTY' and q.name.startswith('Inner court return')]:delete_tree(o)
# The camera dressing beyond the two aisles used uniformly spaced bays.
# Trim back to the surveyed row ends, align retained openings to the unit widths.
east_N=[(40,60.625),(60.625,93.125),(93.125,120.25),(120.25,147.125),(147.125,160.5)]
east_S=[(40.25,60.25),(60.25,80),(80,100.875),(100.875,120.625)]
west_N=[(-189.375,-159.5),(-159.5,-135),(-135,-97.375),(-97.375,-79.875)]
west_S=[(-169.625,-140.375),(-140.375,-119.5),(-119.5,-100.5),(-100.5,-80.25)]
for o in [q for q in court.all_objects if q.type=='EMPTY' and 'shop bay ' in q.name]:
 i=int(o.name.split('shop bay ')[1].split('.')[0]); isN=o.location.y>0
 target= (east_N if isN else east_S) if o.location.x>0 else (west_N if isN else west_S)
 if i>=len(target):delete_tree(o);continue
 l,r=target[i]
 original=(135 if isN else 134.75)/7 if o.location.x>0 else (79.125 if isN else 104.875)/5
 # Use actual header span, since source groups can include a clipped bay.
 v=np.array([q.co for q in next(k for k in o.children if k.type=='MESH').data.vertices])
 original=max(.1,np.ptp(v[:,0]))
 o.location.x=(l+r)/2;o.scale.x=(r-l)/original
# Keep the shops in the court study. Walls outside the developed area are neutral.
with b.data.libraries.load(str(OUT/'Walls.blend'),link=False,relative=True) as (a,d):
 d.collections=[n for n in a.collections if n.startswith('G    PLAN')]
G=d.collections[0]
S.collection.children.link(G)
excluded=[]
def replaced(o):
 k=o.get('Plan kind');z=o.get('Plan zone');x=o.get('Plan x1');u=o.get('Plan x2')
 if k=='Front':
  if z in ('B','C','Palais','Food','North'):return True
  if z=='West' and x>=-189.375 and u<=-39.5 and x not in (-80.25,):return True
  if z=='East' and x>=40 and (u<=160.5 if o['Plan y1']>0 else u<=120.625):return True
 if k=='Return':
  if z in ('A','B','C'):return True
  if z=='East' and x in (40.,40.25):return True
 if k=='Boundary' and z in ('South','North') and o['Plan y1']==o['Plan y2'] and (o['Plan y1']< -160 or o['Plan y1']>=239):return True
 return False
for o in list(G.all_objects):
 if o.get('Plan no') and replaced(o):
  excluded.append(o['Plan no']);drop(o)
 elif o.name.startswith('Floor   /'):o.location.z=-.009
 elif o.name.startswith('Gallery subfloor'):o.location.z=-.075
 elif o.type=='MESH' and o.get('Plan kind')=='Partition':
  x1,x2=sorted([float(o['Plan x1']),float(o['Plan x2'])])
  y1,y2=sorted([float(o['Plan y1']),float(o['Plan y2'])])
  if x2>-170.0 and x1<-151.5 and y2>-113.5 and y1<-50.0:
   for v in o.data.vertices:
    if v.co.z>10.4:v.co.z=10.4
   o.data.update()
for c in G.children:
 if c.name.startswith('09 '):c.hide_viewport=True
# Keep the original kiosk display and court furniture. Clear an aisle between
# entrance A and the marquee. The middle sets are in the side seating area.
for obj in list(court.all_objects):
 if obj.type=='EMPTY' and obj.name.startswith('Table group'):
  x,y,z=obj.location
  if abs(x-2)<.1 and 40<y<52:obj.location=((-8 if y<45 else 8),123,0)
  if y>99 and y<118:obj.location.x=math.copysign(8.3,x)
  if 60<y<99:obj.location.x=math.copysign(5.5,x)+.46
  # Keep the two cross-aisles behind the column bins open. The four tables
  # by the bins are turned across the rows. Their original positions were guesses.
  if 42<y<43 and x==-14.:obj.location.x=-13.28
  if 42<y<43 and x==-30.:
   obj.location.x=-31.46;obj.location.y=43.75;obj.rotation_euler.z=rad(90)
  if abs(y-102.)<.1:obj.location.y=103.34
  if 42<y<43 and x in (-22.,18.):
   obj.location.y=44.99;obj.rotation_euler.z=rad(90)
  if 48<y<50 and x in (-20.,20.):
   obj.location.y=49.92;obj.rotation_euler.z=rad(90)
  if 48<y<50 and x==11.:
   obj.location.x=12.;obj.rotation_euler.z=rad(90)
  obj.name='Table group   /   %.2f, %.2f'%(obj.location.x,obj.location.y)
# Consistent base and flooring, with open corridors from the threshold to the junction.
ob('Study base •').location.z-=.16
drop(ob('Polished limestone'))
def floorbands(x):
 if x< -349.5:l,r=-26.625,27.125
 elif x< -189.25:l,r=-15.375,15.25
 elif x< -39.75:l,r=-15.875,45.
 elif x<40.25:l,r=-25,54.25
 elif x<120.6:l,r=-.5,29.75
 elif x<160.5:l,r=-15.375,29.75
 elif x<270.25:l,r=-15.375,15.625
 else:l,r=-17.625,15.625
 if -189.65<x< -169.1:l=-161.045
 if 249.65<x<270.8:l=-179.125
 if -10.5<x<11:r=233.625
 if -20<x<21:yield 99.8,139.45
 yield l,r
field=Mesh(street,'Mall concourses   /   tiled floor')
stone=[cmat('limestone %02d'%i) for i in range(6)]
rng=random.Random(9902)
for i in range(-267,268):
 x=i*1.5
 a,bx=x-.75,x+.75
 for j in range(-180,236):
  y=j+(i%2)*.5
  if not any(l-1.01<=y<=r+.01 for l,r in floorbands(x)):continue
  l,r=y,y+1
  if y< -147:
   l=max(y,-179.125 if x>0 else -161.045)
  r=min(r,233.625)
  if r<=l+.025:continue
  tile(field,rng.choice(stone),x,(l+r)/2,0,1.487,r-l-.012)
# A single low grout bed beneath the tiles; floors of tenant areas sit above it.
for x0,x1,y0,y1 in [(-401,401,-27,55),(-10.25,10.65,55,233.625),(-20,21,99,140),(-189.125,-169.625,-161.045,-27),(250.125,270.25,-179.125,-27)]:
 field.rect(quarry,x0,x1,y0,y1,-.052,-.015)
field.emit()
# Floor keys along the aisle and the four course bands in front of the well.
keys=Mesh(street,'Gallery floor   /   inlaid crosses and pilaster lines')
for x in np.arange(-396,398,6):
 for y in range(-174,234,6):
  if -132<=x<=138 and -21<=y<=54:continue
  if any(l+.4<y<r-.4 for l,r in floorbands(x)):tile(keys,brown,x,y,.004,.36,.36)
for y in [63.25,97,103.1,135.6,141.75,173.75,199.75,224]:
 tile(keys,brown,.5,y,.006,39.4 if 100<y<139 else 19.5,.39)
for x in [-16.8,17.8]:tile(keys,brown,x,119.4,.006,.36,32.6)
keys.emit()
# A recycling station and basin feet had overlapping footprints. Pull the one bin
# west and shorten the outside edges of the two troughs, preserving recorded belt axes.
bins=ob('Food hall • recycling')
for v in bins.data.vertices[:7*56]:
 v.co.x-=1.68;v.co.y-=.64
for v in bins.data.vertices[2*392:3*392]:
 v.co.x-=3.26;v.co.y-=.97
for v in bins.data.vertices[392:2*392]:
 v.co.x-=.59;v.co.y-=.42
bins.data.update()
for side,key in [(1,'East'),(-1,'West')]:
 obj=ob(key+' • dry channel')
 for v in obj.data.vertices:
  x=v.co.x*side
  if x>17.69:v.co.x=side*(17.69+.59*(x-17.69))
 obj.data.update()
# The original shell and court studies used placeholder signs. Replace them with
# the six hand-finished meshes, preserving the edit to the terracotta fascia.
ys=cfg['sign'][2]
module('palais')
# Raised sign box in front of the lease line.
o=Mesh(street,'Palais Royal   /   projected sign fascia')
o.rect(chalk,4.1,34.95,-25.21,ys-.56,10.75,17.06)
o.rect(trim,3.99,35.06,ys-.76,ys-.39,16.7,17.07)
o.rect(iron,3.98,35.07,-25,ys-.45,10.55,11.4)
o.emit(.03)
# Set the shop behind its own grille in the reference period.
for o in list(court.all_objects):
 if o.type=='LIGHT' and o.name.startswith('Palais ceiling'):o.data.energy=1000
# New wall inserts and ceiling returns need no doors across the public east–west route.
print('Master plate',len(set(excluded)),'survey records replaced by detailed geometry')


# Remove the temporary blackout surround and the duplicated raised floor below the
# long skylight. Keep the 14 structural supports and all of the overhead detailing.
eastwell=ob('08 | Curb, inner reveals & lower truss',site)
assert len(eastwell.data.vertices)==280,len(eastwell.data.vertices)
remove_faces(eastwell,lambda v:128<=v.index<136 or v.index>=248)
eastwell.name='08 | East gallery clerestory   /   open at ground level'


# Replace the illustrative service grid on the measured north roof.
module('northdeck')
