"""Side elevations in the 16.7 and 19.0 second views. Shop signs are unreadable."""
ice=mat('Food hall   /   opaque display panels','779ca0',.09,.45,('8bb4b3',.62))
stripe=mat('Food hall   /   cool window stripe','428893',.1,.31)
keylime=mat('Food hall   /   green laminate','699d2e',.03,.39,('92bc43',.77))
lime=mat('Food hall   /   green stripes','a4c944',.02,.51)
walnut=mat('Food hall   /   faux stone','685245',.06,.52,('997864',1.81))
linoleum=mat('Food hall   /   recessed bay floor','b6aca4',0,.4,('b1a99f',.7))
# Cornice for the dining room. Small points visible at the two long edges.
cornice=Mesh(arcade,'Rotunda   /   pencil trim, lamps and perimeter molding')
for x in (-19.32,20.45):
 cornice.box(cream,x,119.59,15.63,.43,39.65,1.09)
 cornice.box(pale,x,119.59,15.04,.44,39.65,.092)
 for y in np.arange(100.21,139.11,.556):
  X=x+.221*(1 if x<0 else -1)
  tube(cornice,brass,(X,y,16.03),(X,y,16.24),.056,8)
  tube(cornice,halogen,(X,y,15.978),(X,y,16.036),.064,10)
cornice.emit()
def band(o,x,y,w,z,h,rows,tone,style):
 # Four distinct tile arrangements observed across the north, east and west returns.
 step=h/rows;cols=int(w/step)
 for j in range(cols):
  for a in range(rows):
   xx=x+step*(j+.5-cols/2);zz=z+step*(a+.5-rows/2)
   if style=='sparse':m=tone if (j+a*2)%4==0 and a%2==0 else tilem
   elif style=='small':m=tone if (j+a)%2==0 else tilem
   else:m=tone if (j+a)%2==0 and a%2==0 else tilem
   o.box(m,xx,y,zz,step-.022,.067,step-.022)
def square_dots(o,x,y,w,z,n,tone,d=.33):
 step=w/n
 for j in range(n):
  for i in range(3):
   xx=x+step*(j+.5-n/2)
   if (j+i)%2:continue
   o.box(tone,xx,y,z+(i-1)*.485,d,.057,d)
def motif(o,x,y,z,w,n):
 # The four contiguous right-angle shapes in the burgundy tile strip.
 step=w/n
 for j in range(n):
  mid=x+step*(j+.5-n/2)
  t=[(-.48,-.29),(-.206,-.29),(-.206,.001),(-.427,.001),(-.427,.289),(.409,.289),(.409,.001),(.103,.001),(.103,-.29),(.511,-.29)]
  for f,g in zip(t,t[1:]):
   o.bar(maroon,(mid+step*f[0],y,z+step*f[1]),(mid+step*g[0],y,z+step*g[1]),.239,.12,(0,1,0))
def rearbay(west):
 X=-19.375 if west else 20.5
 y0,y1,y2=(99.75,119.125,139.5) if west else (99.875,119.25,139.25)
 for j,(u,v) in enumerate([(y0,y1),(y1,y2)]):
  zname=(('414   /   dark green tile','412   /   deep recess') if west else ('264   /   lime counter','266   /   white counter'))[j]
  name=zname.split(' ')[0]
  w=v-u
  pr=group(arcade,'Dining   /   '+zname,(X,(u+v)/2,0),90 if west else -90)
  pr['Reference']='Montage   /   '+('19.0 s' if west else '16.7 s')+'   •   Unit '+name
  o=Mesh(arcade,zname,pr)
  def local(Y):return (Y-(u+v)/2)*(1 if west else -1)
  o.box(chalk,0,.538,13.164,w,1.19,6.241)
  o.box(tilem,0,.083,10.152,w,.409,.281)
  o.box(cream,0,4.85,10.219,w,9.8,.382)
  if name=='412':
   checkers(o,0,-.122,11.816,23,.697,maroon,1)
  elif name=='264':
   square_dots(o,0,-.125,w-2.177,11.798,34,maroon,.492)
  else:square_dots(o,0,-.126,w-2.37,11.757,34,border,.326)
  # The lease line remains visible in G behind the exposed jambs.
  for side in (-1,1):
   o.box(pale,side*(w*.5-.336),4.823,5.035,.661,9.669,10.07)
   x=side*(w*.5-.262)
   o.box(tilem,x,0,5.013,.524,1.046,10.026)
   for z,h,m in [(.24,.482,black),(2.861,.196,border),(8.256,.253,border)]:
    o.box(m,x,-.024,z,.536,1.086,h)
  o.box(linoleum,0,5.12,-.022,w,10.29,.058)
  back=tilem if name=='414' else (walnut if name=='264' else (cream if name=='266' else rear))
  o.box(back,0,9.65,5.,w,.349,10.)
  for x in [-5,0,5]:down(o,x,1.88,10.026,.238)
  if name=='412':
   # At 19.0 the northern half of the west wall recedes out of sight.
   o.box(iron,0,9.42,.247,w-.67,.134,.494)
   o.box(ice,0,9.41,4.92,w-.67,.116,9.241)
   o.box(iron,-w*.309,9.273,3.59,3.56,.13,7.165)
   o.box(rear,-w*.309,9.135,3.456,3.18,.179,6.912)
   for X0 in (-3.1,3.1):
    o.box(nickel,X0,6.356,10.0,2.11,2.11,.102)
    for m in range(8):o.box(iron,X0+(m-3.5)*.207,6.356,9.94,.092,1.906,.063)
  else:
   # The service openings do not fill the full width of the leases.
   left,right={'414':(-8.59,6.27),'264':(-4.57,6.34),'266':(-6.47,6.79)}[name]
   x=(left+right)*.5;wid=right-left
   if name=='264':
    o.box(tilem,-7.184,.029,5.113,4.703,1.079,10.225)
    for z in (.273,2.861,8.256):o.box(border,-7.184,-.518,z,4.733,.055,.262)
    o.box(keylime,0,5,8.938,w-1.22,1.155,2.11)
    o.box(teal,0,3.83,8.857,10.05,.62,1.33)
    for s in [-1,1]:
     tube(o,teal,(s*5.06,3.5,8.85),(s*5.06,4.16,8.85),.662,28)
     tube(o,nickel,(s*3.6,3.85,9.43),(s*3.6,3.85,10.18),.048,10)
    o.box(iron,2.05,9.39,3.51,3.289,.21,7.02)
    o.box(dark,2.05,9.217,3.391,3.062,.14,6.78)
   if name=='414':
    for k in range(-5,6):
     for i in range(5):
      o.box(border,k*1.482+.736*(i%2),9.458,1.4+i*1.756,.309,.047,.309)
    o.box(black,0,7.696,3.21,w-1,3.471,.21)
    o.box(teal,0,8.21,1.575,w-1,2.52,3.15)
   if name=='266':
    o.box(pale,x,4.92,8.698,8.043,.401,2.64)
    o.box(iron,x,4.83,10.018,10.23,.524,.19)
    o.box(border,1.29,9.43,4.69,3.21,.369,7.613)
    o.box(metal,x,8.426,3.16,w-2,2.36,.23)
   o.box(keylime if name=='264' else tilem,x,1.73,1.49,wid,2.37,2.98)
   o.box(black,x,1.683,.227,wid,2.48,.454)
   surface=marble if name!='414' else border
   o.box(surface,x,1.527,3.049,wid+.5,2.922,.267)
   o.box(wood if name=='414' else chalk,x,.104,2.948,wid+.542,.128,.22)
   if name=='414':
    band(o,x,.514,wid,1.61,2.292,5,border,'small')
    o.box(wood,x,.519,.415,wid,.168,.169)
   if name=='264':
    for k in range(48):
     o.box(lime if k%4==0 or k%9==2 else keylime,x+(k-23.5)*wid/48,.528,1.643,wid/48-.012,.059,2.314)
    for rr,ma in [(.81,teal),(.726,cream),(.603,maroon),(.436,cream),(.351,border)]:
     tube(o,ma,(x,.412-.045*(1-rr),1.611),(x,.476,1.611),rr,40)
    o.box(nickel,x-1.89,2.129,3.649,2.39,.99,.912)
    o.box(metal,x-1.878,1.642,3.737,2.,.22,.536)
   for xx in [x-2,x+2]:
    o.box(cream,xx,1.786,9.968,3.37,.328,.107)
    o.box(soft,xx,1.786,9.875,3.22,.29,.082)
   light(hlight,'Side stall   /   '+name,(x,1.586,9.632),114,7.829,(1,.86,.64),(x,3.621,3.083),1.87,parent=pr)
  o.emit(.01)
rearbay(True);rearbay(False)


# Corner columns, checkered west return, red and cream meander at the east return.
for west in [True,False]:
 X=-19.375 if west else 20.5
 o=Mesh(arcade,'Corner column   /   '+('west' if west else 'east'))
 for z,h,r,m in [(5.049,10.098,1.088,tilem),(.261,.522,1.13,onyx),(2.822,.299,1.127,border),(8.414,.33,1.127,border)]:
  tube(o,m,(X,139.23,z-h/2),(X,139.23,z+h/2),r,40)
 o.emit()
 a0,a1,y=(-19.375,-9.875,139.5) if west else (10.5,20.5,139.25)
 w=a1-a0
 pr=group(arcade,'North return   /   '+('408' if west else '270'),((a1+a0)/2,y,0))
 o=Mesh(arcade,'North return   /   '+('blue inset' if west else 'red serpentine tile'),pr)
 o.box(chalk,0,.47,13.263,w,1.02,6.167)
 o.box(tilem,0,.067,10.205,w,.41,.203)
 o.box(cream,0,2.754,10.234,w,5.719,.337)
 if west:
  checkers(o,-.044,-.094,11.759,15,.575,maroon,1)
  o.box(linoleum,0,2.513,-.012,w,5.074,.052)
  o.box(ice,0,2.786,5.071,w,.289,10.142)
  o.box(stripe,0,2.613,2.318,w,.078,.889)
  o.box(border,0,2.603,.283,w,.128,.25)
  for x in np.arange(-w/2+1.21,w/2,1.218):o.box(ice,x,2.619,5.27,.031,.067,9.678)
  for x in [-2.22,2.22]:down(o,x,.956,10.065,.222)
  light(hlight,'Blue return   /   downlight',(0,.92,9.948),48,5.429,(.63,.915,1),(0,2.789,5.),1.169,parent=pr)
 else:
  motif(o,-.175,-.114,11.84,8.532,4)
  o.box(tilem,0,5.361,5.035,w,.326,10.071)
  o.box(maroon,0,1.216,1.534,w,2.39,3.068)
  o.box(onyx,0,1.031,3.056,w+.181,2.646,.211)
  o.box(maroon,0,.046,.686,w+.081,.179,.736)
  o.box(black,0,.191,.215,w,.429,.413)
  band(o,0,-.047,w-.173,1.675,1.116,3,maroon,'small')
  band(o,0,5.158,w-.256,4.236,1.167,3,maroon,'small')
  o.box(maroon,0,1.269,8.58,w,1.117,2.735)
  for i in range(4):o.box(silver,0,.667,7.728+.374*i,w-.57,.142,.204)
  for x in [-2.784,.194,3.21]:o.box(maroon,x,.565,8.611,.137,.188,2.219)
  o.box(maroon,0,4.25,3.18,w,1.79,.34)
  o.box(iron,-.967,4.782,3.738,3.37,.91,.822)
  for i in range(6):o.box(nickel,2.32,4.372,3.27+.321*i,2.769,1.46,.052)
  light(hlight,'Red return   /   counter',(0,.13,9.551),53,4.9,(1,.85,.718),(0,3.36,3.27),.73,parent=pr)
 inner=(w/2+.49)*(1 if west else -1)
 pilaster(o,inner)
 o.box(tilem,inner,2.67,5.063,.812,5.325,10.126)
 o.emit(.013)
