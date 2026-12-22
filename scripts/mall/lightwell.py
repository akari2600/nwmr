"""Correct north service deck, exterior glazing and roof over the food bays.
The reference plane here is the roof surface behind the taller north parapet.
"""
o=Mesh(oculus,'Upper roof   /   44 × 45½ ft, open plinth')
xleft,xright=-21.5,22.5
yback,yfront=96.875,142.375
edged(o,gravel,(xleft,xright,yback,yfront),20.17,20.5,(cx,cy,8.66))
ring(o,pale,cx,cy,18.1875,44,45.5,4.55,.48)
ring(o,metal,cx,cy,20.536,44.18,45.7,.16,.29)
for i in range(29):
 for y in (yback,yfront):o.box(silver,xleft+.69+i*1.516,y,18.19,.094,.172,4.52)
 for x in (xleft,xright):o.box(silver,x,yback+.673+i*1.576,18.19,.181,.096,4.52)
# Each glass sector terminates in a straight curb face. The edge facing A is flat.
# The 17.6 ft dimension is across those parallel faces. Across vertices it is 18.22 ft.
rho=8.8/cos(pi/12)
for j in range(12):
 def at(m,r,z):return polar(m+.5,12,r,z)
 o.prism(iron,[at(j,8.91,20.47),at(j,9.36,20.47),at(j+1,9.36,20.47),at(j+1,8.91,20.47)],(0,0,.763))
 o.bar(metal,at(j,rho,21.19),at(j+1,rho,21.19),.47,.198)
 o.bar(iron,at(j,9.295,20.642),at(j+1,9.295,20.642),.25,.129)
ringxy(o,slate,cx,cy,20.5,8.58,.57,.23,96)
o.emit()
o=Mesh(oculus,'Rotunda   /   12 sector glazing')
lattice=Mesh(oculus,'Radial glazing bars   /   divided triangular lights')
for j in range(12):
 def station(k,t):return polar(k+.5,12,rho*t,25.-3.75*t)
 # Glazing on the two sides of each crossbar is individually selectable.
 o.poly(glass,[station(j,.52),station(j+1,.52),(cx,cy,25.)])
 o.poly(glass,[station(j,1),station(j+1,1),station(j+1,.52),station(j,.52)])
 lattice.bar(slate,station(j,.03),station(j,1.01),.142,.206)
 lattice.bar(silver,V(station(j,.03))+V((0,0,.111)),V(station(j,1.01))+V((0,0,.111)),.212,.059)
 lattice.bar(slate,station(j,.52),station(j+1,.52),.087,.116)
 for t in [.32,.75,.954]:
  p=V(station(j,t))
  tube(lattice,chrome,p+V((0,0,.13)),p+V((0,0,.182)),.043,6)
tube(lattice,metal,(cx,cy,24.91),(cx,cy,25.119),.357,12)
lattice.emit()
g=o.emit()
g['Center X ft']=cx;g['Center Y ft']=cy;g['Curb across flats ft']=17.60;g['Glass peak ft']=25.
g['Ceiling cut ft']=rad0*2;g['Soffit elevation ft']=ceiling
g['References']='Panshot 17.4, 18.0 and 18.6 s. North drone 00:00 to 00:39.47. Twelve sloping facets with a narrow mid rail.'
# Low vent with service ladder and flashing visible at the front left.
o=Mesh(oculus,'North wall louver, roof service steps and conduit')
x=15.58
o.box(slate,x,144.014,18.102,5.15,3.23,4.226)
o.box(nickel,x,144.,20.23,5.27,3.354,.128)
o.box(dark,x-.83,145.64,18.48,2.42,.044,2.21)
for i in range(10):o.box(metal,x-.83,145.726,17.59+i*.204,2.482,.16,.076)
for j in range(7):o.box(silver,x+.452+j*.278,145.687,18.163,.085,.139,3.40)
for s in [-1,1]:
 o.box(silver,x+2.59*s,143.414,18.199,.114,1.826,4.361)
for i in range(8):o.box(nickel,x,143.271,16.33+i*.491,4.005,.19,.094)
o.box(metal,-.51,140.48,20.56,2.342,1.033,.156)
o.box(chalk,-.51,140.48,20.65,2.361,1.041,.053)
o.emit(.013)
