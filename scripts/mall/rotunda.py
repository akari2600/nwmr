"""Food court geometry. The passage from the marquee to A stays open."""
cx,cy,ceiling,rad0=cfg['oculus']
# Fill a rectangular slab up to a round opening. A square curb fits the recess
# cut in the existing roof model. No cap, cylinder or duplicate ceiling plugs it.
def edged(o,m,rect,z0,z1,hole,r=0,n=96):
 l,rgt,bot,up=rect
 x,y,a=hole
 half=min(x-l,rgt-x,y-bot,up-y)-.05
 assert half>a
 roof(o,m,l,rgt,bot,up,z1,[(x-half,x+half,y-half,y+half)],z1-z0)
 for j in range(n):
  def pt(k,d=0):
   t=k*math.tau/n
   xx,yy=cos(t),sin(t)
   scale=a if not d else half/max(abs(xx),abs(yy))
   return (x+scale*xx,y+scale*yy,z0)
  o.prism(m,[pt(j),pt(j,1),pt(j+1,1),pt(j+1)],(0,0,z1-z0))
# The annular trim and shallow flaring light well seen at 00:17–00:19.
o=Mesh(oculus,'Recess   /   17 ft clear opening')
edged(o,cream,(-20,21,99.45,139.85),ceiling,ceiling+.32,(cx,cy,rad0))
for r,d,h,m in [(8.50,.21,-.12,tilem),(8.69,.085,-.08,brass),(8.82,.16,-.035,pale)]:
 ringxy(o,m,cx,cy,ceiling+h,r,d,-h+.054,128)
def polar(j,n,r,z):return (cx+r*cos(math.tau*j/n),cy+r*sin(math.tau*j/n),z)
for j in range(128):
 for ra,rb,za,zb in [(8.50,8.517,ceiling,16.45),(8.517,8.614,16.45,20.17),(8.614,8.614,20.17,21.11)]:
  o.poly(cream,[polar(j,128,ra,za),polar(j,128,rb,zb),polar(j+1,128,rb,zb),polar(j+1,128,ra,za)])
ringxy(o,metal,cx,cy,20.97,8.58,.31,.167,96)
o.emit()
module('lightwell')
o=Mesh(oculus,'Ring of miniature lamps, downlights and return grilles')
for j in range(112):
 p=V(polar(j,112,8.696,ceiling-.095))
 tube(o,brass,p,p+V((0,0,-.045)),.074,10)
 tube(o,halogen,p+V((0,0,-.04)),p+V((0,0,-.124)),.07,12)
for j in range(14):
 x,y,_=polar(j+.5,14,11.025,ceiling)
 down(o,x,y,ceiling,.302,soft)
 if j%2:light(hlight,'Rotunda   /   downlight',(x,y,ceiling-.16),59,1.13,(1,.76,.58),(x,y,0))
for j in range(8):
 x,y,z=polar(j+.5,8,15,ceiling)
 o.box(pale,x,y,z-.019,1.95,1.61,.041)
 for i in range(6):ring(o,gate,x,y,z-.047,1.78-.221*i,1.46-.201*i,.056,.045)
for j in range(14):
 x,y,z=polar(j,14,12.3,ceiling)
 tube(o,brass,(x,y,z),(x,y,z-.19),.04,8)
 tube(o,iron,(x,y,z-.17),(x,y,z-.22),.09,8)
o.emit()
# Ceiling planes at the approach (11.00 ft recessed 2x2 tray) and Entrance A (11.90 ft smooth plaster tray).
def stepped_lid(y0,y1,w,z_side,z_mid,n,acoustic_mid=True,south_cap=0.0):
 o=Mesh(north,n)
 xL,xR=-6.6,7.6
 xl,xr=.5-w/2,.5+w/2
 y_start=y0+south_cap
 # Outer storefront soffit margins
 for a,d in [(xl,xL),(xR,xr)]:
  o.rect(cream,a,d,y0,y1,z_side,z_side+.32)
  if acoustic_mid:
   for Y in np.arange(y0+1.66,y1-1,2):o.box(trim,(a+d)/2,Y,z_side-.009,d-a,.026,.019)
   for X in np.arange(a+2,d-.1,2.):o.box(trim,X,(y0+y1)/2,z_side-.008,.027,y1-y0,.019)
 if south_cap>0.01:
  o.rect(cream,xL,xR,y0,y_start,z_side,z_side+.32)
  o.rect(cream,xL,xR,y_start-.18,y_start+.08,z_side,z_mid+.32)
 # Central recessed ceiling tray
 o.rect(cream,xL,xR,y_start,y1,z_mid,z_mid+.32)
 for xs in (xL,xR):
  o.rect(cream,xs-.16,xs+.16,y_start,y1,z_side,z_mid+.32)
  o.box(pale,xs,(y_start+y1)/2,z_side+.05,.24,y1-y_start,.12)
 if acoustic_mid:
  for Y in np.arange(y_start+1.66,y1-1,2):o.box(trim,.5,Y,z_mid-.009,xR-xL,.026,.019)
  for X in np.arange(xL+1.1,xR-.1,2.):o.box(trim,X,(y_start+y1)/2,z_mid-.008,.027,y1-y_start,.019)
 # Continuous perimeter warm mini-bulb chase along stepped tray edges
 zb=z_side+.06 if acoustic_mid else z_mid-.12
 for xb in (xL+.14,xR-.14):
  o.box(brass,xb,(y_start+y1)/2,zb+.05,.12,y1-y_start,.08)
  for Y in np.arange(y_start+.35,y1-.2,.55):
   tube(o,brass,(xb,Y,zb+.02),(xb,Y,zb-.03),.048,8)
   tube(o,halogen,(xb,Y,zb-.025),(xb,Y,zb-.095),.055,10)
 if south_cap>0.01:
  yb=y_start+.14
  o.box(brass,.5,yb,zb+.05,xR-xL-.2,.12,.08)
  for X in np.arange(xL+.45,xR-.35,.55):
   tube(o,brass,(X,yb,zb+.02),(X,yb,zb-.03),.048,8)
   tube(o,halogen,(X,yb,zb-.025),(X,yb,zb-.095),.055,10)
 # Recessed downlights, centered HVAC diffusers, and soft area pools
 for j,Y in enumerate(np.arange(y_start+3.5,y1-1,7.65)):
  for X in (-3.6,4.6):
   down(o,X,Y,z_mid,.28)
  if j%2==0:
   light(hlight,'Approach   /   paired cans',(.5,Y,z_mid-.15),283,9,(1,.78,.57),(.5,Y,0),3.4)
  if j%3==1:
   o.box(slate,.5,Y,z_mid-.031,1.57,1.62,.069)
   for i in range(9):o.box(metal,.5-.66+i*.166,Y,z_mid-.081,.051,1.46,.048)
 o.emit()
stepped_lid(54.25,99.75,80,10.36,11.00,'Food stalls   /   approach ceiling',acoustic_mid=True,south_cap=0.95)
stepped_lid(139.42,233.67,48,10.46,11.90,'Gallery to A   /   end soffit',acoustic_mid=False,south_cap=0.0)
# The two end bays are 20 ft wide on the leasing drawing. Preserve sight all the
# way through the center rather than closing the chamber with a backdrop.
def checkers(e,x,y,z,count,step,tone,style=0):
 for j in range(count):
  u=x+(j+.5-count/2)*step
  if style==0:
   for i in [-1,0,1]:e.box(tone if (i+j)%2 else tilem,u,y,z+step*i,step-.025,.065,step-.025)
  elif style==1:
   # Alternating maroon squares with four small contrasting inserts.
   if j%2==0:
    e.box(tone,u,y,z,step-.023,.077,step-.023)
    for i in [-1,1]:e.box(tone,u,y,z+.69*step*i,step-.034,.08,step*.34)
   else:
    for i in [-1,1]:e.box(tone,u,y,z+.44*step*i,step*.71,.08,step*.57)
def pilaster(o,x):
 o.box(tilem,x,0,5.15,1.06,.95,10.3)
 for z,h,w,m in [(.28,.56,1.1,iron),(2.96,.36,1.117,border),(8.31,.31,1.14,border),(10.12,.32,1.2,pale)]:
  o.box(m,x,0,z,w,1.06,h)
module('stalls')
# Lintel at each end with open soffit below. Central tray clears 11.90 ft at A and 11.00 ft at stage.
for y,ang,w,z_mid,z_side in [(139.375,0,20.375,11.90,10.46),(99.78,180,19.75,11.00,10.36)]:
 g=group(arcade,'Open end to '+('A' if ang==0 else 'stage'),(.46,y,0),ang)
 o=Mesh(arcade,'High return   /   north-south threshold',g)
 o.rect(cream,-7.1,7.1,-.15,.03,z_mid,16.39)
 o.rect(cream,-7.1,7.1,.03,.82,z_mid+.34,16.39)
 o.rect(pale,-7.1,7.1,-.22,-.15,z_mid,z_mid+.24)
 for s in (-1,1):
  a,d=sorted([s*7.1,s*w/2])
  o.rect(cream,a,d,-.15,.03,z_side,16.39)
  o.rect(cream,a,d,.03,.82,z_side+.34,16.39)
  o.rect(pale,a,d,-.22,-.15,z_side,z_side+.24)
 o.box(trim,0,0,15.37,w,.28,.113)
 # Vertical warm mini-bulb chases climbing up the Rotunda bulkhead to the 16.00 ft cornice.
 for side in (-1,1):
  xb=side*7.02
  o.box(brass,xb,-.18,(z_mid+16.05)/2,.14,.10,16.05-z_mid)
  for zb in np.arange(z_mid+.15,16.02,.52):
   tube(o,brass,(xb,-.19,zb),(xb,-.24,zb),.048,8)
   tube(o,halogen,(xb,-.23,zb),(xb,-.30,zb),.055,10)
 if ang==180:
  for x in [-14.9,14.9]:
   o.box(cream,x,.13,13.22,10,.81,6.42)
   checkers(o,x,-.36,12.08,20,.416,maroon)
   o.box(tilem,x,1.,5.15,10,1.,10.3)
   o.box(border,x,.39,6.13,9.3,.34,1.77)
   o.box(cream,x,.37,2.98,9.2,.58,3.1)
   for h in [.31,4.28,9.66]:o.box(nickel,x,.022,h,9.54,.23,.18)
 else:
  light(hlight,'Header   /   wash',(.5,138.64,12.1),94,6,(1,.84,.56),(.5,138.93,14.5),.7)
 o.emit()
# Side stall at the main entrance to the court. Low glass, sloped lid,
# stainless edge and red paneling are visible in the later pan.
o=Mesh(arcade,'East counter   /   curved display case')
o.box(maroon,15.94,53.83,1.03,9.16,2.41,2.06)
o.box(iron,15.94,53.87,.147,9.23,2.47,.291)
for i in range(3):
 x=12.89+i*3.05
 o.box(silver,x,52.645,1.92,2.97,.125,.15)
 o.box(rust,x,52.602,1.04,2.75,.12,1.43)
 for j in range(6):
  y=52.6+.78*(j/6)**1.25;Y=52.6+.78*((j+1)/6)**1.25
  z=2.06+1.34*sin(j*pi/12);Z=2.06+1.34*sin((j+1)*pi/12)
  o.poly(shop,[(x-1.49,y,z),(x+1.49,y,z),(x+1.49,Y,Z),(x-1.49,Y,Z)])
  for sign in (-1,1):o.bar(silver,(x+sign*1.502,y,z),(x+sign*1.502,Y,Z),.066)
 o.box(soft,x,53.69,3.29,3.01,.45,.068)
 o.box(metal,x,53.93,3.39,3.01,1.24,.129)
 for j in range(2):o.box(silver,x,53.54,2.1+j*.61,2.92,1.6,.073)
o.emit()
# End-to-end gallery. A rhythm of jambs, field tile and quiet closed shops leaves
# the photographed opening between the two north booths at its full width.
for side,x in [(-1,-9.875),(1,10.5)]:
 intervals=([139.5,159.5,173.75,199.75,216,233.625] if side<0 else [139.25,159.125,171.25,178.125,199,219.625,233.625])
 for j,(y0,y1) in enumerate(zip(intervals,intervals[1:])):
  length=y1-y0
  pr=group(north,('West' if side<0 else 'East')+'   /   approach to A',(x if not(side>0 and y0>=178) else 10.25,(y0+y1)/2,0),90 if side<0 else -90)
  o=Mesh(north,'Concourse A   /   tenant face %02d'%j,pr)
  o.box(cream,0,.84,9.59,length,2,1.74)
  o.box(iron,0,.05,8.72,length,.29,.16)
  o.box(rear if j%2==0 else tilem,0,2.34,5.22,length,.32,10.44)
  for ss in (-1,1):
   xx=ss*(length/2-.235)
   o.box(tilem,xx,.83,5.16,.47,2.1,10.33)
   for h in (.32,3.2,8.32):o.box(border,xx,.79,h,.49,2.19,.27)
  if j==3: # Open display behind the storefront glass
   for k in range(5):o.box(nickel,(k-2)*(length-.75)/4,.22,4.32,.084,.21,8.64)
   o.box(iron,0,.21,.3,length,.23,.61)
   o.poly(shop,[(-length/2,.2,.5),(length/2,.2,.5),(length/2,.2,8.7),(-length/2,.2,8.7)])
  else:gridgate(o,0,.44,length-.93,8.61)
  o.emit(.012)
for x in [-9.38,10.38]:
 for y in (67.8,83.4,99.73):
  o=Mesh(north,'Marquee approach   /   striped pilaster')
  o.box(tilem,x,y,5.17,.92,.93,10.34)
  for z in (.28,2.85,8.45):o.box(border,x,y,z,1.,.97,.29)
  o.emit()
# Additional floor and ceiling light is an interpretation of an operating mall.
light(hlight,'Rotunda   /   diffuse skylight',(.5,119.625,20.8),2229,14,(.76,.88,1),(.5,119.625,0),gloss=False)
light(hlight,'Rotunda   /   reflected light',(.5,119.625,9.15),572,12,(.88,.82,.70),(.5,119.625,20.63))
