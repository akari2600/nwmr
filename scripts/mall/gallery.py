"""Static gallery crossings. Continue the center court ceiling out to the plan edges.
No slab passes through the east well, including on the flanks of the B junction.
"""
def gallery():
 c=new('Galleries   /   junctions with B and C',street)
 l=new('Galleries   /   indirect pools',c)
 joint=mat('Gallery   /   enamel spline','b7ad9e',.06,.55)
 def bank(n,x0,x1,y0,y1,z,ys):
  obj=Mesh(c,n)
  obj.rect(cream,x0,x1,y0,y1,z,z+.37)
  for x in np.arange(x0,x1-.02,2):
   obj.box(joint,x,(y0+y1)/2,z-.012,.023,y1-y0,.026)
  for y in np.arange(y0,y1-.02,2):
   obj.box(joint,(x0+x1)/2,y,z-.013,x1-x0,.024,.026)
  nx=max(1,round((x1-x0)/7.25));step=(x1-x0)/nx
  for i in range(nx):
   x=x0+step*(.5+i)
   for j,y in enumerate(ys):
    down(obj,x,y,z,.272)
    if i%3==0 and (j%2==1 or len(ys)==1):
     u=x+.41*step
     obj.box(cream,u,y,z-.044,1.71,1.71,.08)
     for r in range(5):ring(obj,joint,u,y,z-.095,1.63-.267*r,1.63-.267*r,.034,.055)
    if i%4==3 and not j%2:
     tube(obj,metal,(x-1.58,y,z-.172),(x-1.58,y,z),.034)
     tube(obj,iron,(x-1.58,y,z-.19),(x-1.58,y,z-.15),.071)
  # Area sources represent groups of recessed lamps, kept out of glazing reflections.
  count=max(1,round((x1-x0)/14.5));span=(x1-x0)/count;dep=(y1-y0)
  for i in range(count):
   u=x0+span*(i+.5)
   ny=max(1,round(dep/15.8))
   for j in range(ny):
    v=y0+(j+.5)*dep/ny
    light(l,n+'   /   lamps',(u,v,z-.22),1.37*span*dep/ny,.8*span,(1,.824,.633),(u,v,.02),.76*dep/ny)
  obj.emit()['Basis']='Estimated ceiling and lamp rhythm continued from center court. Edge follows the plan.'
 bank('West   /   anchor approach',-401,-349.375,-26.91,27.42,10.41,[-22,-14,-6,2,10,18,25])
 bank('West   /   in front of 712',-349.375,-189.25,-15.57,15.44,10.41,[-11,-3,5,12])
 bank('West   /   C junction',-189.25,-161.0,-15.48,45.35,10.41,[-10,-2,6,14,22,30,38])
 bank('East   /   west of B',178,242,-15.57,15.88,10.37,[-11,-3,5,12])
 bank('East   /   south side of arcade',242,378,-17.98,-7.92,10.37,[-12.3])
 bank('East   /   north side of arcade',242,378,5.92,15.89,10.37,[10.7])
 bank('East   /   anchor approach',378,401,-17.98,15.88,10.37,[-13,-5,3,11])
 o=Mesh(c,'Arcade   /   support bases and caps')
 for x in range(250,371,20):
  for y in (-8.6,6.6):
   for z,d,w,m in [(.31,.62,1.55,iron),(.668,.095,1.47,brass),(2.879,.278,1.431,border),(8.453,.272,1.442,border),(9.83,.349,1.585,pale),(9.994,.144,1.62,trim)]:
    o.box(m,x,y,z,w,w+.05,d)
  light(l,'Arcade   /   reflected light',(x,-1,9.08),274,14,(.95,.89,.82),(x,-1,18),7.5)
  light(l,'Arcade   /   downlight',(x,-1,15.03),170,16,(.84,.9,1),(x,-1,0),9)
 o.emit(.019)
gallery()
