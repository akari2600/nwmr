"""C, B and A. Local X is image right. Y is positive towards the interior.
Dimensions use the sill as datum, except for the tall sign at the street edge of A.
"""
pos={'A':(.5,233.625,0),'B':(260.5,-179.125,0),'C':(-179.375,-161.04501,0)}
roots={k:group(portals[k],k+'    /    Threshold datum',v,180 if k=='A' else 0) for k,v in pos.items()}
for key,root in roots.items():
 root['Basis']='Northwest-Walls.svg. Exterior faces local −Y. Local datum centered at glass.'
 root['Source']={'C':'Southwest photograph. Old Navy side.','B':'Final Hour 08:07–08:20. Directory side.','A':'North elevation photograph. Entrance to food court.'}[key]
 root['Alignment residual px']=round(cfg['fits'][key],2)
def part(k,n):return Mesh(portals[k],k+'    /    '+n,roots[k])
def child(k,n,p=(0,0,0),angle=0):
 o=group(portals[k],k+'    /    '+n,p,angle);o.parent=roots[k];return o
def plane(o,m,x0,x1,y,z0,z1):
 o.poly(m,[(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)])
def frieze(o,m,width0,width1,y,depth,lo,hi):
 o.prism(m,[(-width0/2,y,lo),(width0/2,y,lo),(width1/2,y,hi),(-width1/2,y,hi)],(0,depth,0))
decal=mat('Sign   /   etched vinyl','f1eadb',0,.43)
flame=glow('Sign   /   red reflective notice','ab3236',.28)
poster=mat('Sign   /   aqua poster','71b2b7',0,.42)
enameled=mat('Sign   /   green bronze','5a5450',.23,.42)
backglass=mat('Sign   /   dark outline','1e1b1a',.34,.32)
ebony=mat('Hall   /   polished planter','181415',.45,.15)
petals=[mat('Sign   /   fan '+name,h,.11,.37) for name,h in zip(['gold','blue','sage','red','olive'],['edc75d','a7b2ce','bcbf93','b3262c','91a680'])]
litpetals=[glow('Sign   /   luminous fan '+str(j),h,4.55 if j!=3 else 1.54) for j,h in enumerate(['fff199','8ed1eb','e8f0da','d31838','93ccbc'])]
bright=glow('Sign   /   cool tubes','f3f7ff',6.4)
# The same logotype is built in two layers so the depth reads from the sidewalk.
def ident(k,back,lo,hi,bottom,top,word,w,h,fan,fw,fh):
 o=part(k,'Red fold, capping and tapered sign board')
 raised=k=='A';ht=hi-lo
 frieze(o,backer,bottom+.63,top+.69,back+.21,.39,lo-.65,hi-.75)
 frieze(o,backglass,bottom+.018,top+.04,back+.013,.305,lo-.06,hi-.12)
 frieze(o,enameled if raised else signface,bottom,top,back,.28,lo,hi)
 o.box(signedge,0,back+.019,hi,top+.115,.45,.172)
 o.box(iron,0,back+.122,lo-.029,bottom,.36,.065)
 o.emit(.022)
 a=part(k,'Five petal sign, folded perimeter and insets')
 logo(a,0,back-.132,fan,fw+.1,fh+.1,backglass,[backglass]*5)
 logo(a,0,back-.222,fan,fw,fh,bright if k=='B' else chalk,litpetals if k=='B' else petals)
 a.emit(.005)
 for face,Y,m,d in [(False,back-.098,backglass,.106),(True,back-.23,{'A':chalk,'B':bright,'C':lens}[k],.025)]:
  tlabel(portals[k],'Northwest Mall',(0,Y,word),w,h,m,'Optima',dep=d,pr=roots[k],tracking=1.08,thicken=.013)
def vinyl(k,o,x,y,z,w,h,mode):
 if mode=='notice':
  o.box(decal,x,y,z,w,.016,h)
  plane(o,flame,x-w/2,x+w/2,y-.012,z+.414*h,z+.5*h)
  for d in (-1,1):
   # Two small printed marks flank the unreadable fine print.
   for i in range(14):
    def f(j):return (x+d*w*.37+.052*w*cos(j*math.tau/14),y-.018,z+.323*h+.052*w*sin(j*math.tau/14))
    o.bar(flame,f(i),f(i+1),.014,.016)
   o.bar(flame,f(2),f(9),.018)
  for j in range(15):
   size=(.5 if j<3 else .91 if j%5!=4 else .78)*w
   zz=z+(.371-j*.057)*h
   plane(o,flame if j<7 else darkmetal,x-size/2,x+size/2,y-.013,zz-h*.013,zz+h*.013)
 else:
  o.box(poster,x,y,z,w,.013,h)
  plane(o,signface,x-.36*w,x+.36*w,y-.017,z-.27*h,z-.12*h)
  logo(o,x,y-.076,z+.013*h,.647*w,.292*h,decal,petals)
  tlabel(portals[k],'Northwest Mall',(x,y-.027,z-.194*h),.665*w,.069*h,decal,'Optima',dep=.005,pr=roots[k],thicken=.007)
  tlabel(portals[k],'ReDiscover',(x,y-.027,z+.31*h),.79*w,.094*h,maroon,'Georgia Italic',dep=.005,pr=roots[k])
  for i in range(3):plane(o,border,x-.32*w,x+.32*w,y-.018,z-(.37+.026*i)*h,z-(.359+.026*i)*h)
def entrance(k,jamb,rail,top,breadth,solid):
 # Four independently selectable door leaves with origins on the pivot line.
 f=part(k,'Sidelights and transoms')
 f.box(nickel,0,-.024,.026,2*jamb,.73,.052)
 for x in (-breadth,-jamb,0.,jamb,breadth):
  f.box(solid,x,.023,top/2,.17,.35,top)
  f.box(nickel if k=='C' else solid,x,-.171,top/2,.061,.065,top)
 for z,h in [(rail,.182),(top-.06,.145)]:f.box(solid,0,0,z,2*breadth,.369,h)
 for l,r in [(-breadth,-jamb),(-jamb,0),(0,jamb),(jamb,breadth)]:
  plane(f,glass,l+.048,r-.048,0,rail+.054,top-.08)
  if abs(l+r)>breadth:
   plane(f,glass,l+.06,r-.06,.022,.31,rail-.07)
   f.box(solid,(l+r)/2,-.02,.165,r-l,.29,.33)
  if k!='A' and abs(l+r)>breadth:
   x=(l+r)/2;w=r-l-.52
   tlabel(portals[k],'ENTRANCE',(x,-.048,top-1.13),w,.493,decal,pr=roots[k],dep=.009)
   tlabel(portals[k],k,(x,-.048,rail+1.23),1.08 if k=='C' else 1.21,1.46,lens if k=='C' else decal,pr=roots[k],dep=.012)
  if k=='A' and abs(l+r)<breadth:
   tlabel(portals[k],'A',((l+r)/2,-.05,8.02),1.413,1.43,lens,pr=roots[k],dep=.012)
 if k=='B':
  for x in [6.88,8.52]:vinyl(k,f,x,-.03,2.55,1.43,1.88,'notice')
  vinyl(k,f,-7.78,-.03,4.65,2.43,2.41,'poster')
 elif k=='C':
  for z in (2.24,4.29):vinyl(k,f,7.92,-.03,z,1.66,1.99,'notice')
 else:vinyl(k,f,-7.19,-.03,4.45,1.83,2.31,'poster')
 f.emit(.012)
 for i in range(4):
  a=1 if i%2==0 else -1
  x0=(-jamb if i==0 else jamb if i==3 else 0)+a*.125
  swing=(-93.5 if i==2 else 100.5) if k=='B' and i>=2 else 0
  parent=child(k,'Door %d   /   pivot'%(i+1),(x0,-.047,0),swing)
  parent['Rest angle']=0.;parent['Photograph angle']=swing
  parent['Width ft']=jamb/2-.15
  o=Mesh(portals[k],k+'    /    Door %d   /   glass, rails and two pulls'%(i+1),parent)
  pale_door=k=='C' and i>=2
  m=silver if pale_door else solid
  thick=.284 if pale_door else .175
  last=jamb/2-.15;mid=a*last/2;zbase=.923 if pale_door else .667 if k=='A' else .195
  for edge in [a*thick/2,a*(last-thick/2)]:
   o.box(m,edge,0,rail/2,thick,.192,rail-.18)
   o.box(iron,edge,.111,rail/2,.049,.018,rail-.21)
  for z,h in [(.063+zbase/2,zbase),(rail-.227,.225)]:
   o.box(m,mid,0,z,last,.194,h)
  if not pale_door:
   o.box(nickel if k!='B' else m,mid,-.086,.174,last-.03,.054,.22)
  plane(o,glass,mid-last/2+.075,mid+last/2-.075,0,zbase,rail-.207)
  for dz in (.42,3.12,rail-.62):
   tube(o,chrome,(-a*.03,0,dz-.16),(-a*.03,0,dz+.16),.049)
  for sign in (-1,1):
   Y=sign*.243; along=a*(last-.128)
   tube(o,chrome,(a*.143,Y,3.315),(along,Y,3.315),.047,14)
   for point in [a*.153,along]:tube(o,chrome,(point,.01,3.315),(point,Y,3.315),.045,12)
   # Door pulls bend in plan and return through two chrome washers.
   xx=a*(last-.116)
   path(o,chrome,[(xx,sign*.115,2.53),(xx,sign*.258,2.53),(xx-a*.20,sign*.299,2.53),(xx-a*.273,sign*.299,2.60),(xx-a*.273,sign*.299,3.29),(xx-a*.20,sign*.299,3.365),(xx,sign*.21,3.365)],.044,12)
   for dz in (2.53,3.34):tube(o,chrome,(xx,sign*.093,dz),(xx,sign*.166,dz),.074,12)
  if k=='B' and i in [1,2]:
   logo(o,mid,-.075,5.02,1.46,.863,decal,[decal]*5)
   tlabel(portals[k],'Northwest Mall',(mid,-.086,4.39),1.63,.16,decal,'Arial',dep=.005,pr=parent)
  o.emit(.008)
def joints(o,x0,x1,z0,z1,y,step=4.6):
 # Clip the two families of 45-degree scoring to the cladding around the recess.
 for s in (-1,1):
  for h in np.arange(-9*step,10*step,step):
   l=max(x0,min((z0-h)*s,(z1-h)*s));r=min(x1,max((z0-h)*s,(z1-h)*s))
   if r-l>.013:o.bar(seam,(l,y,s*l+h),(r,y,s*r+h),.022,.025,(0,1,0))
def jambs(k,dep,ht,head,outer,side,m):
 o=part(k,'Folded cladding, returns and recessed soffit')
 for sign in (-1,1):
  a,d=sorted([side*sign,sign*outer])
  o.rect(m,a,d,-dep,.42,-.18,head)
  joints(o,a,d,0,head,-dep-.006,4.42 if k=='C' else 4.75)
  if k=='B':
   for i in range(-4,6):
    for dr in (-1,1):
     t=4.75*i
     lo=max(-dep,min(-dr*t,dr*(head-t)));hi=min(0,max(-dr*t,dr*(head-t)))
     if hi>lo+.14:o.bar(seam,(sign*(side-.002),lo,t+dr*lo),(sign*(side-.002),hi,t+dr*hi),.021,.021,(1,0,0))
 o.rect(m,-outer,outer,-dep,.42,head,ht)
 joints(o,-outer,outer,head,ht,-dep-.006,4.42 if k=='C' else 4.75)
 o.rect(m,-side,side,-.036,.45,10.825 if k=='C' else 10.624,head+.07)
 o.box(m,0,-dep-.015,ht-.135,outer*2+.094,.189,.27)
 o.box(seam,0,-dep-.04,ht-.29,outer*2+.078,.068,.026)
 o.box(nickel,0,-dep*.492,ht+.021,outer*2+.06,dep+.462,.047)
 for x in [-7.15,-2.36,2.36,7.15] if k=='C' else [-7.55,-2.53,2.53,7.55]:
  y=-1.34 if k=='C' else -3.
  down(o,x,y,head,.23 if k=='C' else .249,halogen)
  light(fills[k],k+'   /   soffit light',(x,y,head-.117),77 if k=='C' else 116,.28,(1,.62,.22) if k=='C' else (1,.8,.57),(x,y/2,1.4),parent=roots[k],spot=94)
  if k=='C':
   light(fills[k],'C   /   light over transom',(x,y,head-.114),77,.245,(1,.51,.12),(x,0,10.99),parent=roots[k],spot=108)
 o.emit(.011)
entrance('C',6.224,6.971,10.825,9.54,nickel)
jambs('C',2.679,19.543,11.932,12.975,9.605,warmwall)
ident('C',-3.136,13.19,16.48,17.22,18.15,14.785,15.68,1.58,17.30,5.54,3.21)
entrance('B',6.012,6.944,10.624,9.54,darkmetal)
jambs('B',6.37,19.89,12.08,12.955,9.73,coolwall)
ident('B',-6.88,13.36,16.88,17.68,18.85,15.168,16.375,1.76,17.83,5.42,3.16)
entrance('A',5.75,6.89,11.9,9.56,nickel)
ident('A',-28.786,22.155,25.89,20.362,21.75,23.773,17.5,1.908,26.584,6.141,3.752)


# Entrance A is a deeper north vestibule at the food-court end.
# The gable and sign have different spans. The two outer columns carry the high rail.
def porch():
 o=part('A','Red returns, shadow gap and upper apron')
 d=6.73;head=11.99;ht=20.12
 for sign in (-1,1):
  x=sign*11.25
  o.box(rust,x,-d/2+.08,head/2,3.52,d+.16,head)
  o.box(backer,x,-d-.054,.27,3.27,.12,.54)
  o.box(backglass,sign*9.49,-d/2,11.067,.18,d+.25,1.88)
 o.rect(rust,-13.014,13.014,-d,.32,head,ht)
 o.rect(backglass,-9.54,9.54,-d-.021,.2,head-.16,head)
 for a,d in [(-9.54,-7.1),(7.1,9.54)]:
  o.rect(iron,a,d,.187,.37,10.38,head-.14)
 for x in (-9.425,9.425):
  o.box(maroon,x,-d-.015,15.69,.056,.05,7.42)
 o.box(backer,0,-d+.174,ht-.166,25.77,.54,.366)
 o.box(rust,0,-d-.036,ht-.40,25.67,.087,.18)
 o.box(slate,0,-d+.152,ht+.074,25.71,.713,.125)
 o.emit(.017)
 o=part('A','Sign rail, arched tie and twin masts')
 yo=-28.50;half=10.95
 for sign in (-1,1):
  x=sign*half
  lathe(o,silver,x,yo,[(0,.59),(.23,.59),(.31,.445),(19.898,.445),(19.99,.536),(20.024,.53)],48)
  for z in [.26,8.21,19.91]:tube(o,nickel,(x,yo,z-.026),(x,yo,z+.026),.485,40)
 o.box(silver,0,yo,20.32,25.8,1.035,.68)
 o.box(nickel,0,yo-.016,19.954,25.82,1.077,.055)
 for x in np.linspace(-10.025,10.025,12):
  o.box(silver,x,yo+.083,21.059,.226,.23,1.)
  o.box(nickel,x,yo+.079,20.696,.335,.363,.064)
 for j in range(42):
  def point(m):
   x=(m-21)*half/21;return (x,yo+.04,14.036-1.538*(x/half)**2)
  o.bar(silver,point(j),point(j+1),.295,.282)
  if j%6==0:
   x,y,z=point(j)
   tube(o,nickel,(x,y-.147,z),(x,y-.178,z),.039,10)
 o.emit(.015)
 # The drone resolves four main gables at the front of A. The narrow
 # shelter has a translucent center and projects past the sign line.
 o=part('A','Four gable frames, open flanks and head flashing')
 g=part('A','Translucent shelter   /   ridge, glazing bars and panels')
 stations=[-32.,-23.58,-15.17,-6.73]
 def incline(x):return 12.365-abs(x)*.3519
 def center(x):return 11.164-abs(x)*.36775
 for sign in (-1,1):
  q=sign*12.05;X=sign*7.67
  for i,y in enumerate(stations):
   o.bar(silver,(0,y,incline(0)-.07),(q,y,incline(q)-.07),.397,.65,(0,1,0))
   o.bar(nickel,(0,y-.021,incline(0)+.153),(q,y-.021,incline(q)+.153),.073,.793,(0,1,0))
   o.bar(silver,(0,y,incline(0)-.319),(q,y,incline(q)-.319),.141,.728,(0,1,0))
   o.box(silver,sign*9.851,y,7.958,4.47,.599,.323)
   o.box(nickel,sign*9.85,y-.068,8.099,4.477,.669,.064)
   o.box(silver,X,y,8.69,.22,.358,1.291)
   o.box(nickel,X,y,8.077,.49,.495,.078)
   if i!=len(stations)-1:
    lathe(o,silver,X,y,[(0,.362),(.27,.363),(.31,.283),(7.73,.283),(7.78,.324),(8.026,.324),(8.15,.431),(8.223,.445)],36)
    tube(o,nickel,(X,y,7.79),(X,y,7.828),.331,24)
  for Y in [-32.2+i*4.28 for i in range(7)]:
   o.bar(chalk,(0,Y,11.155),(X,Y,8.335),.303,.368,(0,1,0))
   o.bar(nickel,(0,Y,11.345),(X,Y,8.525),.114,.433,(0,1,0))
   if Y<-9:
    g.poly(glass,[(0,Y,center(0)),(X,Y,center(X)),(X,Y+4.28,center(X)),(0,Y+4.28,center(0))][::sign])
  for x in [X,X*.51]:
   g.box(silver,x,-19.36,center(x),.137,25.78,.162)
   g.box(nickel,x,-19.36,center(x)+.085,.216,25.748,.078)
  o.box(silver,X,-19.36,7.964,.282,25.746,.368)
  o.box(nickel,X,-19.36,8.215,.287,25.778,.135)
  o.box(silver,sign*10.95,-19.36,8.088,.173,25.73,.249)
  o.box(silver,sign*10.95,-28.5,8.369,.459,.815,.441)
 o.box(silver,0,-19.364,11.148,.488,25.96,.341)
 o.box(silver,0,-19.363,12.30,.25,25.81,.189)
 for Y in (-31.94,-23.58,-15.15,-7.009):
  o.box(silver,0,Y,10.857,.719,.856,.32)
  o.box(soft,0,Y,10.66,.558,.612,.096)
  light(fills['A'],'A   /   canopy fixture',(0,Y,10.549),46,2.5,(1,.85,.67),(0,Y,0),parent=roots['A'])
 o.emit(.013);g.emit()
 roots['A']['Clear plan ft']=11.50
 roots['A']['Depth to outer gable ft']=32.
 roots['A']['Depth to sign masts ft']=28.5
 roots['A']['Source']='A photograph and north drone, 0–39.5 s. Approximate depths from joint image registration. The 11.5-foot plan line fixes the four door centers as a group.'

 # The bollard in the photograph is beyond the central mullion on the apron.
 o=part('A','Concrete bollard and post shoes')
 lathe(o,marble,.02,-33.28,[(-.12,.524),(.06,.524),(2.05,.505),(2.15,.466),(2.18,.22),(2.18,.001)],40)
 for z in [1.87,2.01]:tube(o,quarry,(.02,-33.28,z),(.02,-33.28,z+.028),.509,40)
 o.emit(.011)
porch()


def apron(k):
 pavement=part(k,'Apron   /   expansion joints and curbs')
 stone1=mat('Apron   /   sidewalk '+k,'af917d' if k=='C' else 'a7a19b',0,.8,('cdb09a' if k=='C' else 'babbb2',1.8))
 brick=mat('Apron   /   brick '+k,'8f6558' if k!='A' else '91665a',.02,.59,('b48d76',3))
 seamstone=mat('Apron   /   sandstone '+k,'74564b',0,.68,('936c56',1.75))
 end={'A':36.6,'C':21.2,'B':21.3}[k]
 pavement.rect(quarry,-38,38,-end,.014,-.299,-.041)
 for j in range(6):
  y=(-j-.5)*end/6
  for i in range(-9,10):
   if k!='A' and abs(i)<2:continue
   tile(pavement,stone1,i*4,y,-.007,3.97,end/6-.025)
 if k=='C':
  for j in range(7):tile(pavement,seamstone,0,(-j-.5)*end/7,-.002,11.948,end/7-.024)
 if k=='B':
  for j in range(49):
   for i in range(-7,8):
    x=i*.875+.436*(j%2)
    if min(6,x+.428)>max(-6,x-.428):
     l=max(-6,x-.428);r=min(6,x+.428)
     tile(pavement,brick if (i-3*j)%5 else seamstone,(l+r)/2,(-j-.5)*end/49,-.014,r-l,end/49-.021)
  pavement.box(nickel,0,-.338,.019,12.38,.26,.075)
  pavement.box(rope,0,1.91,.021,12.51,3.49,.052)
 for x in [-27,27]:
  pavement.box(brick,x,-end+.301,-.023,22,.63,.098)
  pavement.box(marble,x,-end-.182,-.116,22,.46,.257)
 if k=='A':
  pavement.box(brick,0,-end+.295,-.092,32,.61,.151)
  pavement.box(marble,0,-end-.157,-.134,32,.353,.233)
 pavement.emit(.01)
for k in ('A','B','C'):apron(k)
light(fills['B'],'B   /   parking light',(15,-22,17.7),2680,22,(.57,.68,1),(.5,-2,8),parent=roots['B'])
light(fills['B'],'B   /   parking spill',(-15,-14,9),1066,13,(.42,.52,.82),(0,0,6),parent=roots['B'])
light(fills['C'],'C   /   shop spill',(0,6,9.75),448,9,(1,.67,.41),(0,2,0),5,parent=roots['C'])
module('passages')
module('gallery')
module('approaches')
