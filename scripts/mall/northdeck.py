"""Service roof behind A. Keep the central fan light visible on the approach.
The north camera controls locate the major service banks. Small fittings are interpretive.
"""
pack=ob('Package units • representative roof clusters',site)
plant=pack.users_collection[0]
def trim_packages():
 ids=set();i=0;v=pack.data.vertices
 # Existing roof packages are complete disconnected records of 328 or 72 vertices.
 # Filter by center of equipment pad, never by individual vertex.
 while i<len(v):
  p=np.array([q.co for q in v[i:i+8]])
  x,y,z=p.mean(0);a,d,h=np.ptp(p,axis=0)
  small=abs(a-6)<.001 and abs(d-6)<.001
  assert small or abs(a/d-11/8)<.01,(i,x,y,a,d,h)
  j=i+(72 if small else 328)
  if (abs(x)<83 and y>55) or (-166<x<-74 and -34<y<58) or (-176<x<-146 and -118<y<-44) or (105<x<165 and -22<y<34):ids.update(range(i,j))
  elif abs(x)<160 and y>55:
   for h0 in range(i,j):v[h0].co.z-=4
  i=j
 assert i==len(v)
 remove_faces(pack,lambda v:v.index in ids)
trim_packages()
duct=ob('Court ducts & sheet flashings',site)
for v in duct.data.vertices:
 if -35<v.co.x< -21 and 61<v.co.y<78:v.co.z-=4
duct.data.update()
pipes=ob('Conduits & sleepers',site)
ductmetal=M('Structural aluminum')
seals=M('EPDM')
patch=M('Roof repairs')
def conduit_bank():
 e=Mesh(plant,'Conduits   /   stepped at the lower deck')
 for a,d,y in [(-398,-160,74),(-395,-40,-49),(40,395,-49),(-374,-160,179)]:
  for j in range(3):
   tube(e,ductmetal,(a,y+.34*j,20.54),(d,y+.34*j,20.54),.12,8)
  for x in range(a,d,12):e.box(seals,x,y+.4,20.22,.55,1.8,.44)
 for x,l,h in [(-344,76,179),(-180,-48,74),(60,-49,55),(193,-49,28),(335,-130,21)]:
  for k in range(2):tube(e,ductmetal,(x+.5*k,l,20.68),(x+.5*k,h,20.68),.12,8)
  for y in range(l,h,10):e.box(seals,x+.25,y,20.27,1.6,.6,.55)
 for side in [-1,1]:
  for y in [74,179]:
   for j in range(3):
    y0=y+j*.33
    path(e,silver,[(side*160,y0,20.51),(side*159.3,y0,20.5),(side*159.1,y0,16.48),(side*36,y0,16.48)],.093)
   for x in range(39,159,8):e.box(iron,side*x,y+.34,16.212,.493,1.53,.423)
  for j in range(5):
   x=side*(36+j*.31)
   tube(e,ductmetal if j%2 else silver,(x,56,16.45),(x,237.4,16.45),.124 if j==1 else .088)
  for y in range(59,237,7):e.box(iron,36.6*side,y,16.18,2.264,.475,.36)
  for y in [118,146,175,195,215]:
   for j in (0,1):
    x=36*side
    path(e,silver,[(x,y+j*.31,16.45),(x-6*side,y+j*.31,16.45),(x-6*side,y+j*.31,17.55)],.078)
  for x,y in [(28,88),(27,190),(53,153),(49,76),(59,141),(66,165),(52,224),(14,185),(17,73),(67,235)]:
   e.box(patch,side*x,y,16.03,4.3,3.35,.066)
   tube(e,ductmetal,(side*x,y,16.038),(side*x,y,16.77),.53,16)
   tube(e,metal,(side*x,y,16.67),(side*x,y,16.94),.796,16)
 e.emit()
conduit_bank();drop(pipes)
def plant_bank():
 e=Mesh(plant,'North roof   /   grouped vents and package units')
 for k,(x,y,s) in enumerate([(44,214,1.04),(33.7,222,.779),(44,200,.78),(35.8,196,.875),(35,174,.764),(36.5,148,.928),(32.5,127,.81),(16,69,.7),(-29.6,93,.87),(-31.1,160,1.21),(-36.3,164,.87),(-42.8,128,1.11),(-45,94,1.142),(-37,208,.84),(34,62,1.094),(42.5,72,.81),(40,123,1.188),(-37.7,76,1.02),(-41,90,.87),(-46,110,1.01),(-26.3,225,.7),(32,94,1.15)]):
  z=16
  e.box(patch,x,y,z+.045,8.63*s,7.03*s,.093)
  e.box(iron,x,y,z+.24*s,6.44*s,5.426*s,.427*s)
  e.box(ductmetal,x,y,z+2.274*s,5.77*s,4.84*s,3.715*s)
  e.box((silver,nickel,metal,rust,slate)[k%5],x,y,z+4.22*s,5.978*s,5.058*s,.175*s)
  e.box(iron,x,y+2.469*s,z+2.506*s,4.15*s,.176*s,2.44*s)
  for i in range(8):e.box(chrome,x,y+2.58*s,z+(1.445+i*.279)*s,4.217*s,.102*s,.098*s)
  for a in [-1,1]:
   X=x+1.2*s*a
   tube(e,seals,(X,y,z+4.29*s),(X,y,z+4.42*s),1.056*s,20)
   for i in range(4):
    dx=s*1.02*cos(i*pi/4);dy=s*1.02*sin(i*pi/4)
    e.bar(ductmetal,(X-dx,y-dy,z+4.47*s),(X+dx,y+dy,z+4.47*s),.055*s)
 e.box(ductmetal,0,57.15,19.08,19.93,4.52,4.169)
 e.box(slate,0,57.2,21.19,20.003,4.66,.192)
 e.box(seals,0,59.393,19.3,19.87,.113,1.602)
 for i in range(7):e.box(nickel,0,59.517,18.66+i*.211,19.9,.147,.053)
 for x in [-4.1,-1.37,1.37,4.1]:
  e.box(patch,x,83.,16.06,2.967,5.25,.134)
  e.box(iron,x,83.,17.628,2.774,4.124,2.965)
  e.box(silver,x,83.,19.17,2.832,4.326,.219)
  e.box(metal,x,85.1,17.522,2.531,.19,1.46)
 r=e.emit(.026);r['Source']='Approximate centers from north drone 32.83 and 37.80 s at the inferred service roof plane. Equipment itself is indicative.'
plant_bank()
