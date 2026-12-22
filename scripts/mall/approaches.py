"""Street edge of the north portal. Trees, paving and small fittings are context.
The end piers and height of the returns come from the two low angles of the drone.
"""
def approaches():
 # The long horizontal runs at the perimeter replace the lower wall-study slabs.
 # Close the narrow sliver behind the southwest and southeast face panels.
 for k,offset in [('C',.0),('B',1.125)]:
  o=part(k,'Flashing and infill at rear of projecting entrance')
  for side in [-1,1]:
   o.box(M('Buff precast'),side*11.3,offset-.021,9.99,3.312,1.52,19.98)
   o.box(M('Silver caps'),side*11.3,offset-.018,20.021,3.454,1.73,.104)
  o.box(M('Buff precast'),0,offset,15.88,20.,1.26,8.22)
  o.box(nickel,0,offset,19.96,20.,1.414,.137)
  o.emit(.014)
 a=part('A','Return walls   /   masonry piers and folded coping')
 stone=mat('Approach   /   mortar','806c58',.02,.85,('947d65',2.9))
 blocks=[mat('Approach   /   brick '+str(i),h,.015,.812) for i,h in enumerate(['715547','83614b','684c40','86614e','7b5d4b','79553e'])]
 rng=random.Random(1979)
 for d in [-1,1]:
  # 74 ft between the inside faces. The stepped brick fins project 22½ ft.
  a.box(stone,38.958*d,-17.977,9.985,3.915,22.55,20.121)
  a.box(silver,38.95*d,-18.01,20.125,4.22,22.768,.337)
  a.box(chalk,38.875*d,-18.017,20.307,4.391,22.828,.093)
  a.box(iron,d*25.97,-7.147,18.38,1.621,.524,.769)
  a.box(metal,d*25.97,-7.314,18.68,1.711,.731,.249)
  a.box(nickel,d*25.97,-7.461,18.255,1.33,.113,.432)
  for j in range(4):a.box(iron,d*25.97,-7.552,18.063+.111*j,1.442,.076,.033)
  for j in range(89):
   z=.111+.225*j
   for u,v in [(0,3.915),(3.915,26.47)]:
    for r in np.arange(-.333*(j%2),v-u,.669):
     lo=max(0,r)+.011;hi=min(v-u,r+.669)-.011
     if hi<=lo+.02:continue
     if u==0:plane(a,rng.choice(blocks),d*(37+lo),d*(37+hi),-29.259,z-.102,z+.102)
     else:a.poly(rng.choice(blocks),[(37*d-d*.007,-29.252+y,z+h) for y,h in ((lo,-.102),(hi,-.102),(hi,.102),(lo,.102))][::d])
  # Surface conduit and narrow wall packs shown on the north elevation.
  x=d*36.721
  path(a,nickel,[(x,-28.66,.21),(x,-28.66,7.75),(x,-27.72,7.75)],.062,8)
  a.box(metal,x,-28.67,6.64,.32,.436,.61)
  a.box(iron,d*25.97,-7.156,18.395,1.384,.78,.265)
 a.emit()['Basis']='North drone. Return depth estimated from the outer corner stations. Brick bond and lighting fittings are interpretive.'
 c=new('A    /    Pavement and planting   •   context',portals['A'])
 o=Mesh(c,'North   /   driveway and pedestrian crossing',roots['A'])
 hot=mat('Approach   /   brick curb','a33a2c',.03,.72,('bc6451',1.41))
 whitepaint=mat('Approach   /   faded paint','ccbfa7',.03,.72,('9d9180',7.7))
 asphalt=mat('Approach   /   asphalt','57514e',.02,.768,('77716d',.69))
 grass=mat('Approach   /   turf','51522d',0,.89,('827a46',1.51))
 for d in [-1,1]:
  o.box(marble,d*103,-35.06,-.114,130,12.33,.172)
  o.box(grass,d*103,-34.43,-.04,130,8.6,.081)
  o.box(marble,d*103,-38.88,-.067,130,.496,.203)
  o.box(hot,d*26.92,-36.613,-.039,20.33,.118,.137)
  # Flared concrete pedestrian ramp flanked by the existing red curb.
  o.poly(marble,[(d*7,-36.4,.013),(d*10.7,-36.4,.013),(d*12.7,-39,-.111),(d*7,-39,-.111)])
  o.box(whitepaint,d*7.58,-51.58,-.11,.382,25.14,.024)
  for i in range(4):
   o.box(whitepaint,d*(10.25+5.01*i),-63.42,-.111,2.48,.462,.016)
  for i in range(14):o.box(whitepaint,d*(13.52+9.42*i),-79.02,-.105,.241,22.96,.01)
  for i in range(10):
   o.box(marble,d*(18.23+9.42*i),-86.7,.151,5.89,.608,.539)
   for j in [-1,1]:o.box(whitepaint,d*(18.23+9.42*i)+j*1.99,-86.7,.439,.429,.583,.014)
 o.rect(asphalt,-168,168,-108.52,-36.876,-.279,-.134)
 o.poly(marble,[(-7,-36.83,-.033),(7,-36.83,-.033),(7,-39,-.126),(-7,-39,-.126)])
 for i in range(6):
  tile(o,whitepaint,0,-40.169-4.11*i,-.119,13.34,1.264)
 for i in [-1,1]:
  # Object placed on either side of the pedestrian opening, including the
  # small square refuse basket shown at image right in the earlier view.
  if i==1:
   x=18.62
   o.box(iron,x,-30.114,1.49,1.648,1.711,2.94)
   for z in (.1,2.883,3.59):o.box(quarry,x,-30.117,z,1.876,1.888,.186)
   for dx in [-.824,.824]:
    for dy in [-.824,.824]:o.box(quarry,x+dx,-30.114+dy,1.88,.184,.184,3.309)
   for r in range(17):o.box(nickel,x-.734+r*.092,-30.999,1.478,.019,.019,2.488)
  o.box(soil,i*22.925,-17.21,.035,14.53,18.821,.111)
  ring(o,quarry,i*22.925,-17.21,.052,14.84,19.122,.196,.203)
  o.box(iron,i*13.63,-36.143,.005,2.72,.707,.05)
  for j in range(21):o.box(metal,i*13.63-.126*(j-10),-36.143,.034,.052,.705,.012)
 o.emit()['Basis']='The ramp, planting and driveway are visual context from the two eras. Parking striping beyond the curb is schematic.'
 scenery(c,grass)

def scenery(c,grass):
 # Deliberately a separate collection. Sparse, angled leaf pairs keep daylight
 # visible between the clumps in elevation and give dappled shadows on the apron.
 bark=mat('Approach   /   bark','504238',0,.87,('796d59',4.75))
 foliage=[mat('Planting   /   north '+str(i),color,0,.68) for i,color in enumerate(['233a24','304326','354e2b','40582a','546632','65743c','586931','7c8045','85934c'])]
 rng=random.Random(668569)
 def v(r,a,z=0):return V((r*cos(a),r*sin(a),z))
 def clump(o,p,size,count,scale,shift=0):
  r0,r1,h=size
  for i in range(count):
   angle=rng.uniform(0,math.tau);s=rng.uniform(-1,1)
   r=rng.random()**.394;w=r*math.sqrt(max(0,1-s*s))
   mid=p+V((w*cos(angle)*r0,w*sin(angle)*r1,s*r*h))
   j=angle+rng.uniform(-1.33,1.33)
   l=scale*rng.uniform(.79,1.36);u=v(l*.63,j,l*rng.uniform(-.55,.78));z=v(l*.355,j+pi/2,l*rng.uniform(-.337,.337))
   q=int(3.98+s*1.34+shift+rng.uniform(-2.71,2.69))
   m=foliage[min(8,max(0,q))]
   o.poly(m,[mid-u,mid-z,mid+u+V((0,0,-.056)),mid+z])
 def stem(o,p,q,r1,r2):
  d=(q-p).normalized();u=d.orthogonal().normalized();w=d.cross(u)
  tangents=[u*cos(i*pi/4)+w*sin(i*pi/4) for i in range(8)]
  o.poly(bark,[center+r*t for center,r in ((p,r1),(q,r2)) for t in tangents],[(i,(i+1)%8,8+(i+1)%8,8+i) for i in range(8)])
 def tree(i,x,y,h,w,a0,near=True):
  o=Mesh(c,'North   /   canopy tree %02d'%i,roots['A'])
  p=V((x,y,0));trunk=[p,p+v(.23,a0,h*.151),p+v(.47,a0+.255,h*.256),p+v(.953,a0+.107,h*.417),p+v(1.311,a0-.18,h*.625)]
  for j,(r1,r2) in enumerate([(.425,.284),(.287,.247),(.255,.212),(.218,.096)]):stem(o,trunk[j],trunk[j+1],r1*h/18,r2*h/18)
  for j in range(11):
   a=a0+2.39996*j+.115*rng.random()
   broad=(1-.055*j)*rng.uniform(.811,1.133)
   start=trunk[2] if j<4 else trunk[3] if j<9 else trunk[4]
   u=p+v(w*.275*broad,a-.17,h*(.444+.031*j))
   end=p+v(w*.641*broad,a,h*(.561+.035*j))
   stem(o,start,u,.137*(1-.041*j),.098);stem(o,u,end,.11,.048)
   for k in range(4):
    d=a+k*2.322+rng.uniform(-.6,.6)
    vel=v(w*rng.uniform(.131,.307),d,h*rng.uniform(.011,.095))
    q=(end if k<3 else u)+vel
    stem(o,end if k<3 else u,q,.055,.018)
    for t in range(3):
     tip=q+v(w*.121,d+t*2.58,rng.uniform(.097,.585))
     if near:stem(o,q,tip,.022,.007)
     clump(o,tip,(w*.197,w*.197,h*.082),105 if near else 28,w*(.039 if near else .077),.531 if j>4 else -.55)
  o.emit()['Basis']='Indicative crown and planting. The earlier north photograph has trees to both sides of the doors.'
 tree(1,-21.82,-16.4,16.9,7.24,.256)
 tree(2,21.97,-20.94,17.81,7.96,2.326)
 tree(3,-54.57,-33.72,21.71,11.94,3.293,False)
 tree(4,-116.32,-34.94,23.53,12.75,4.421,False)
 # Small hedges and ornamental grasses.
 o=Mesh(c,'North   /   underplanting',roots['A'])
 for d in (-1,1):
  for i in range(28):
   z=rng.uniform(1.35,2.6)
   xx=d*rng.uniform(17.11,28.33);yy=rng.uniform(-23.46,-10.1)
   clump(o,V((xx,yy,z*.56)),(1.994,1.886,z*.72),111,.419,-1.221)
  for i in range(53):
   p=V((d*rng.uniform(14.94,26.64),rng.uniform(-26.29,-24.63),.056))
   for j in range(19):
    angle=rng.uniform(0,math.tau);h=rng.uniform(.59,1.98);w=rng.uniform(.52,1.27)
    m=rng.choice(foliage[4:]+[grass])
    u=v(.059,angle+pi/2)
    mid=p+v(.36*w,angle,.71*h)
    o.poly(m,[p-u,p+u,mid+u,mid-u])
    o.poly(m,[mid-u,mid+u,p+v(w,angle,h)])
 o.emit()
approaches()
