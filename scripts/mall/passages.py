"""Paired south galleries, B directory and foliage at sill."""
directory_white=glow('Directory   /   white diffusion acrylic','bcedfc',2.75)
ink=mat('Directory   /   navy print','304965',.04,.54)
maps=[glow('Directory   /   ink '+str(i),color,.8) for i,color in enumerate(['157b99','ac596a','2b77b9','bbc642','b1c1bf'])]
basecol=mat('Directory   /   sandy enamel','ccbd9e',.24,.46)
post=mat('Directory   /   champagne','bfa985',.46,.24)
def directory():
 pr=child('B','Directory   /   approach from doors',(-.395,12.55,0))
 pr['Basis']='Final Hour at 08:07, 08:11 and 08:14.83. Right post is about 12.6 ft inside.'
 o=Mesh(portals['B'],'B    /    Directory   /   rounded case and finials',pr)
 for side in [-1,1]:
  x=side*2.20
  lathe(o,post,x,0,[(0,.34),(.077,.349),(.135,.297),(.17,.165),(6.23,.166),(6.29,.204),(6.39,.194),(6.432,.091)],32)
  lathe(o,chrome,x,0,[(6.54+.153*sin(i*.1*pi),.153*cos(i*.1*pi)) for i in range(-5,6)],24)
  o.box(basecol,side*1.974,0,3.346,.163,.423,5.625)
  for z in (.775,5.91):o.box(chrome,side*2.038,0,z,.388,.114,.153)
 for z in (.611,6.033):o.box(basecol,0,0,z,4.01,.428,.153)
 o.box(directory_white,0,0,3.32,3.804,.332,5.323)
 def point(i,r,y):
  t=pi*i/52
  return (r*cos(t),y,6.01+.872*r*sin(t))
 for j in range(52):
  for l,r,matl,y,t in [(1.04,1.79,basecol,-.149,.294),(1.743,1.836,post,-.215,.428),(1.014,1.061,post,-.174,.343)]:
   o.prism(matl,[point(j,l,y),point(j,r,y),point(j+1,r,y),point(j+1,l,y)],(0,t,0))
 # Loop braces arch out from the back of the casing.
 for side in [-1,1]:
  path(o,silver,[(side*(1.714-.9*i/19),.19+.712*sin(pi*i/19),6.01+1.288*sin(pi*i/19)) for i in range(20)],.095,12)
 o.emit(.016)
 for i,ch in enumerate('DIRECTORY'):
  ang=(i-4)*.329
  obj=tlabel(portals['B'],ch,(1.375*sin(ang),-.201,6.02+1.199*cos(ang)),.116 if ch=='I' else .259,.347,black,'Arial Bold',dep=.049,pr=pr,thicken=.009)
  obj.rotation_euler.y=ang
 o=Mesh(portals['B'],'B    /    Directory   /   backlit plan circa closing',pr)
 for xx in [-1.771,1.771]:o.box(ink,xx,-.174,5.13,.014,.008,1.518)
 for z in [4.371,5.899]:o.box(ink,0,-.174,z,3.56,.008,.014)
 # Indistinct labels are grouped strokes. No tenant list is inferred.
 random0=random.Random(72822)
 for i in range(4):
  for j in range(24):
   x0=-1.709+i*.865;z=5.807-.0578*j
   if j%8==0:
    o.box(ink,x0+.362,-.179,z,.744,.013,.048)
   elif j%8<7:
    for xx,w in [(x0,.09),(x0+.125,random0.uniform(.299,.51)),(x0+.669,.048)]:
     o.box(ink,xx+w/2,-.175,z,w,.011,.013)
 tlabel(portals['B'],'LEGEND',(-.76,-.187,4.032),.38,.059,ink,dep=.006,pr=pr)
 for i in range(4):
  o.box(maps[i],-.945,-.175,3.926-i*.094,.062,.01,.043)
  o.box(ink,-.635,-.176,3.926-i*.094,.39,.011,.015)
 # The miniature plan in the video has the two exit passages along its top.
 # Mirror the plan by turning it around on the face of the case.
 for key,points in units.items():
  if key.startswith('K-'):continue
  x,y=np.mean(points,axis=0)
  cat=(0 if x>0 else 1) if y<0 else (2 if x>0 else 3)
  if key in ['Old-Navy','Palais-Royal','Studio-44','OfficeMax','Piccadilly']:cat=4
  p=[(-u*.00303,-.185,2.745-v*.00303) for u,v in points]
  o.poly(maps[cat],p)
  for a0,a1 in zip(p,p[1:]+p[:1]):o.bar(directory_white,a0,a1,.004,.004)
 for side in (-1,1):o.box(maps[4],side*1.44,-.184,2.58,.412,.011,1.15)
 for ch,x,z in [('A',.473,2.912),('B',.242,3.122),('C',-.351,3.118),('D',-.839,2.856),('E',-1.034,2.297),('F',-.661,2.162),('G',-.661,2.356),('H',.147,2.307),('I',.683,2.301)]:
  tlabel(portals['B'],ch,(x,-.202,z),.086 if ch!='I' else .04,.124,directory_white,dep=.003,pr=pr)
 logo(o,0,-.207,.999,.638,.282,decal,petals)
 o.box(ink,0,-.201,.798,.756,.009,.122)
 tlabel(portals['B'],'Northwest Mall',(0,-.21,.797),.682,.077,decal,'Optima',dep=.004,pr=pr)
 o.emit()
 light(fills['B'],'B   /   cool light from map',(0,-.28,2.93),31,3,(.46,.82,1),(0,-2.,0),4,parent=pr)
directory()
def doorplant():
 # Small arcing leaves on the pot propping the right-hand pair at B.
 o=part('B','Dracaena at threshold')
 xx=.599;yy=-3.692
 lathe(o,ebony,xx,yy,[(0,.591),(.059,.675),(1.35,.82),(1.411,.842),(1.433,.866),(1.488,.841),(1.50,.787),(1.287,.757)],40)
 tube(o,soil,(xx,yy,1.23),(xx,yy,1.299),.765,32)
 rng=random.Random(5987)
 for q,(dx,dy,h) in enumerate([(-1.38,-.148,3.222),(-.437,.046,2.721),(-.914,-.076,3.685),(.155,-.18,2.218)]):
  def stem(t):return V((xx+.184*(q-1.5)+t*dx,yy+t*dy,1.23+(h-1.23)*t))
  tube(o,soil,stem(0),stem(1),.042,9)
  for i in range(13):
   theta=2.4*i+q*1.43
   v=V((cos(theta),sin(theta),0));u=V((-v.y,v.x,0));p=stem(.36+i*.052);size=rng.uniform(.88,1.54)
   def tip(t):
    mid=p+v*(size*(t-.316*t*t))+V((0,0,size*(1.88*t-(2.93-.128*i)*t*t)))
    r=max(.001,.12*(sin(t*pi)**.747))
    return [mid+u*r,mid+V((0,0,r*.323)),mid-u*r]
   tone=rng.choice(leaf)
   for j in range(8):
    l,r=tip(j/8),tip((j+1)/8)
    for m in [0,1]:o.poly(tone if m else leaf[(q+i)%len(leaf)],[l[m],l[m+1],r[m+1],r[m]])
 o.emit()
doorplant()


# The wall traces include the change in width beside 460 and the C utility return.
from layout import schedule
offwhite=mat('Passage   /   lay-in panels','ece3d2',.04,.64)
pistachio=mat('Passage   /   pale display','c2d7c5',.07,.39)
tilepink=mat('Passage   /   terracotta tile','a76359',.15,.36)
vert=mat('Passage   /   green aluminum','193d38',.45,.28)
def lining(k,r):
 side=-1 if r['x1']<pos[k][0] else 1
 name=r['units'];run=abs(r['y2']-r['y1'])
 mid=(r['y2']+r['y1'])/2
 c=portals[k];pr=child(k,'Unit '+name+'    /    passage face',(r['x1']-pos[k][0],mid-pos[k][1],0),-90*side)
 g=Mesh(c,k+'    /    Return and storefront '+name,pr)
 pr['Plan no']=r['no'];pr['Basis']=r['source']
 if name in ['Old-Navy','Utility-512']:
  g.box(pale,0,.175,5.20,run,.35,10.4)
  g.box(black,0,-.025,.28,run,.097,.56)
  g.box(tilem,0,-.052,9.2,run,.134,.45)
  g.box(brass,0,-.06,2.45,run,.124,.043)
  for x in np.arange(-run/2+.3,run/2,10):
   g.box(cream,x,-.02,5.13,.27,.163,10.26)
   g.box(black,x,-.12,.295,.309,.19,.59)
  if name=='Utility-512':
   g.box(nickel,0,-.13,3.5,3.56,.19,7)
   g.box(pale,0,-.241,3.45,3.29,.087,6.86)
   g.box(chrome,-1.39,-.313,3.15,.112,.078,1.03)
  g.emit(.018);return
 green=name in ['300','302','306','462','464','506']
 tone=vert if green else darkmetal
 split=name in ['302','300','462','460','512','314']
 backing=pistachio if name in ['302','512','460'] else pale if name in ('300','462') else rear
 h=8.79
 g.box(chalk,0,.97,9.6,run,2.05,1.64)
 g.box(tone,0,.048,10.31,run,.297,.156)
 g.box(tone,0,.046,h,run,.313,.175)
 g.box(iron,0,.143,.185,run,.233,.375)
 g.box(backing,0,3.26,h/2,run,.34,h)
 for i in (-1,1):
  g.box(tone,i*(run/2-.159),1.49,5.157,.321,3.37,10.315)
 if split:
  # Display units, window mullions and vertical bars.
  count=max(3,math.ceil(run/6.94))
  for i in range(count):
   x=-run/2+i*run/count;xx=x+run/count
   if name!='302':g.box(tone,x,.14,h/2,.127,.28,h)
   plane(g,shop,x,xx,.117,.34,h-.072)
   down(g,(x+xx)/2,1.35,8.786,.224,soft)
  if name in ['462','300','460']:
   g.box(maroon,0,1.71,.686,run-.72,2.53,1.37)
   g.box(chalk,0,1.714,1.39,run-.68,2.69,.073)
   g.box(brown,0,2.481,5.451,run-1.83,.99,.23)
   if name=='462':
    g.box(maroon,-1.1,.04,9.38,run-3.03,.12,1.08)
    # No assumed tenant lettering on unconfirmed bays.
   if name=='300':
    for x in [-6.53,-.51,5.58]:
     g.box(pale,x,2.,4.31,5.51,.24,5.09)
     g.box(silver,x,1.866,4.37,4.99,.079,4.27)
    tube(g,maroon,(-6.53,1.29,0),(-6.53,1.29,1.52),1.306,32)
    tube(g,cream,(-6.53,1.29,1.52),(-6.53,1.29,8.81),.683,32)
    tube(g,marble,(-6.53,1.29,.18),(-6.53,1.29,.33),1.348,32)
  if name in ['302','306']:
   g.box(pistachio,0,.612,4.46,run-.61,.146,8.32)
   g.box(soft,0,.373,8.49,run-.888,.37,.064)
   g.box(soft,0,.27,.62,run-.78,.09,.109)
   g.box(metal,0,.34,8.48,run-.61,.11,.156)
   for i in range(32):
    for j in range(2):
     g.box(tilepink if (i%7) else iron,-run/2+.16+.265*j,-.031,i*.255+.236,.242,.307,.24)
  light(fills[k],k+'   /   window '+name,(0,1.49,8.54),171 if k=='B' else 64,run-1.67,(.81,.91,1) if name=='302' else (1,.81,.63),(0,2,2.8),1.51,parent=pr)
 else:
  gridgate(g,0,.373,run-.631,8.729,.06)
  g.box(iron,0,.513,8.54,run-.72,.41,.323)
  for i in [-1,1]:g.box(nickel,i*(run/2-.385),.43,4.12,.168,.21,8.24)
 g.emit(.015)
for row in schedule():
 if row['kind'] in ['Return','Front'] and row['zone'] in ['B','C'] and row['units']:lining(row['zone'],row)
# Cover the short change between hall B and the optical store at the south end.
o=part('B','Optical shop return and step')
o.box(chalk,-10.125,60.875,5.21,.52,4.,10.42)
o.box(black,-9.97,60.875,.27,.46,4.07,.54)
o.box(tilem,-9.693,.178,5.24,.57,.42,10.48)
o.emit(.018)
def lid(k):
 rose=mat('Passage   /   warm rose bulkhead','ddd0c6',.04,.64)
 def acoustic_zone(o,x0,x1,y0,y1,z,step=2.0):
  o.rect(cream,x0,x1,y0,y1,z,z+.29)
  for Y in np.arange(y0,y1,step):
   o.box(offwhite,(x0+x1)/2,Y,z-.015,x1-x0-.1,.028,.03)
  for X in np.arange(x0+.5,x1-.1,step):
   o.box(offwhite,X,(y0+y1)/2,z-.014,.028,y1-y0,.028)
 def fixtures(o,y0,y1,z,pitch=6.5,dx=5.0,diffusers=True,mul=1.0):
  for j,y in enumerate(np.arange(y0+3.0,y1-1.5,pitch)):
   for x in (-dx,dx):
    down(o,x,y,z,.289,halogen)
   if diffusers and j%3==1:
    o.box(metal,0,y-.4,z-.038,1.55,1.55,.052)
    for i in range(6):ring(o,pale,0,y-.4,z-.082,1.45-.19*i,1.45-.19*i,.026,.05)
   if j%3==2:
    tube(o,chrome,(1.17,y,z-.176),(1.17,y,z),.035)
    tube(o,darkmetal,(1.17,y,z-.199),(1.17,y,z-.154),.075)
   if j%2==0 or j==1:
    strength=(520 if y<14 else 350 if y<55 else 240)*mul
    light(fills[k],k+'   /   downlights',(0,y,z-.14),strength,13.0,(1,.815,.602),(0,y,0),4.6,parent=roots[k])
 o=part(k,'Stepped ceiling, upper bulkheads and lighting')
 if k=='C':
  # Entrance C (Court No. 3): 11.00 ft smooth south -> 17.00 ft smooth high hall + east sloped skylight -> 10.41 ft north junction
  yS,yN,yEnd=49.05,110.42,145.69
  xL,xR=-10.2,10.2
  # South corridor (smooth painted plaster, clearing 10.825 ft Entrance C glass)
  o.rect(cream,xL,xR,-.04,yS,11.00,11.30)
  o.rect(cream,xL,-9.75,-.04,yS,10.30,11.05)
  o.rect(cream,9.75,xR,-.04,yS,10.30,11.05)
  fixtures(o,0,yS,11.00,pitch=6.5,dx=5.0,diffusers=True,mul=.55)
  # High Court No. 3 hall (17.00 ft smooth plaster)
  o.rect(cream,xL,9.95,yS,yN,17.00,17.34)
  # West upper wall & tall cream pilasters + north/south stepped bulkheads
  o.rect(cream,-10.25,-9.75,yS,yN,10.30,17.34)
  o.rect(cream,xL,9.95,yS-.35,yS+.15,11.00,17.34)
  o.rect(cream,xL,9.95,yN-.15,yN+.35,10.41,17.34)
  o.box(pale,0,yS,11.06,19.8,.42,.14)
  o.box(pale,0,yN,10.47,19.8,.42,.14)
  for py in np.arange(yS+5.0,yN-3.0,15.0):
   o.box(cream,-9.55,py,8.5,.46,.95,17.0)
   o.box(black,-9.55,py,.28,.50,1.00,.56)
   o.box(cream,9.55,py,5.5,.46,.95,11.0)
   o.box(black,9.55,py,.28,.50,1.00,.56)
  fixtures(o,yS+1.5,yN-1.5,17.00,pitch=8.5,dx=4.8,diffusers=True,mul=.48)
  # East-side sloped lean-to clerestory skylight: (x=9.75, z=17.00) -> (x=16.875, z=11.00)
  sy0,sy1=yS+0.45,yN-0.45
  sx0,sx1=9.75,16.875
  sz0,sz1=17.00,11.00
  # Low shelf sealing above Unit 506 / Utility-512
  o.rect(cream,sx0,sx1+.4,sy0-.4,sy1+.4,10.35,sz1)
  o.box(darkmetal,sx0,(sy0+sy1)/2,sz0-.08,.24,sy1-sy0,.24)
  o.box(darkmetal,sx1,(sy0+sy1)/2,sz1+.08,.28,sy1-sy0,.24)
  # Triangular cream cheek walls closing north and south ends of the lean-to skylight
  for sy,dy in [(sy0,-.32),(sy1,.32)]:
   o.prism(cream,[(sx0,sy,sz1),(sx1,sy,sz1),(sx0,sy,sz0)],(0,dy,0))
  # Sloped glazing panels, dark diagonal rafters, and horizontal mid-purlin
  nb=15
  for i in range(nb):
   ya=sy0+(sy1-sy0)*i/nb;yb=sy0+(sy1-sy0)*(i+1)/nb
   o.poly(glass,[(sx0,ya,sz0),(sx1,ya,sz1),(sx1,yb,sz1),(sx0,yb,sz0)])
   o.bar(darkmetal,(sx0,ya,sz0),(sx1,ya,sz1),.16,.24,(0,1,0))
  o.bar(darkmetal,(sx0,sy1,sz0),(sx1,sy1,sz1),.18,.26,(0,1,0))
  mx,mz=(sx0+sx1)/2,(sz0+sz1)/2
  o.box(darkmetal,mx,(sy0+sy1)/2,mz,.14,sy1-sy0,.18)
  # Soft sky fill through east sloped clerestory
  for py in (65,85,100):
   light(fills[k],'C   /   clerestory skylight',(12.2,py,14.2),420,16,(.80,.90,1),(0,py,2.0),6,parent=roots[k])
  # North junction transition (2x2 acoustic tile matching West C junction at 10.41 ft)
  acoustic_zone(o,xL,xR,yN,yEnd,10.41,step=2.0)
  fixtures(o,yN,yEnd,10.41,pitch=7.0,dx=5.0,diffusers=True,mul=.45)
 else:
  # Entrance B: 10.70 ft 2x2 south -> 14.00 ft smooth raised middle bay -> 10.35 ft 2x2 north
  yS,yN,yEnd=64.50,113.25,163.75
  xL,xR=-10.65,10.15
  # South bay (2x2 acoustic tile, cleanly clearing 10.624 ft Entrance B glass)
  acoustic_zone(o,xL,xR,-.04,yS,10.70,step=2.0)
  o.rect(cream,xL,-10.15,-.04,yS,10.30,10.74)
  o.rect(cream,9.65,xR,-.04,yS,10.30,10.74)
  fixtures(o,0,yS,10.70,pitch=6.5,dx=5.2,diffusers=True,mul=1.0)
  # Middle raised bay (14.00 ft smooth painted plaster with warm rose/cream upper fascia walls)
  o.rect(cream,xL,xR,yS,yN,14.00,14.32)
  o.rect(rose,-10.65,-10.35,yS,yN,10.30,14.32)
  o.rect(rose,9.72,10.15,yS,yN,10.30,14.32)
  o.rect(rose,xL,xR,yS-.30,yS+.15,10.70,14.32)
  o.rect(chalk,xL,xR,yN-.20,yN+.35,10.35,14.32)
  # Crisp white transverse drywall drop fascia on the north step (Photo 015, 091, 151)
  o.box(chalk,-.25,yN,10.50,20.5,.75,.34)
  o.box(pale,-.25,yS,10.76,20.5,.38,.14)
  fixtures(o,yS+1.5,yN-1.5,14.00,pitch=7.5,dx=5.2,diffusers=True,mul=.85)
  # North bay (2x2 acoustic tile matching East Gallery 10.37 ft)
  acoustic_zone(o,xL,xR,yN,yEnd,10.35,step=2.0)
  fixtures(o,yN+1.5,yEnd,10.35,pitch=6.8,dx=5.2,diffusers=True,mul=.80)
 o.emit()
 for x in (-9.39,9.39):
  for y in ([51.1,98.5,137.] if k=='C' else [49.5,89.,127.,149.]):
   g=part(k,'Lintel cap and edge light')
   g.box(pale,x,y,9.873,.507,.978,.88)
   g.box(nickel,x,y,9.4,.545,1.03,.081)
   g.emit(.023)
lid('C');lid('B')
