"""Convert the surveyed SVG centerlines to separate walls and storefronts.
One output record per edge from Northwest-Walls, preserving even excluded linework.
All data values use the shared feet grid. Never re-scale Blender SVG imports here.
"""
from pathlib import Path
import sys, math, json, csv
P=Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent/'court'))
from plan import walls,units
def on(p,a,b):
 return abs(math.dist(p,a)+math.dist(p,b)-math.dist(a,b))<.00001
def contains(a,b,shape):
 return any(on(a,c,d) and on(b,c,d) for c,d in zip(shape,shape[1:]+shape[:1]))
def edges():
 seen=set()
 for key,lines in walls.items():
  for j,(a,b) in enumerate(lines):
   pair=tuple(sorted([a,b]))
   assert pair not in seen,(key,j,a,b)
   seen.add(pair)
   adj=[k for k,ps in units.items() if contains(a,b,ps)]
   yield key,j+1,a,b,adj

def rule(k,j,a,b,adj):
 (x,y),(X,Y)=a,b
 u=adj[0] if adj else ''
 if k.startswith('K-'):return 'Reference','Kiosk'
 if k.startswith('Steps'):return 'Reference','Stair lines'
 if k in ('Roof','Rear-outline'):return 'Reference','Roof or screen'
 if k in ('West-return','East-return') or k=='West-anchor' and j==1 or k=='East-anchor' and j==1:return 'Reference','Cropped anchor extension'
 if k=='Hall4':return 'Opening','C'
 if k=='Entry-A' and j==5:return 'Opening','A'
 if k=='West-anchor' and j==5:return 'Opening','D'
 if k=='Passage-B' or k=='Passage-B2':return 'Return','B'
 if k=='West-seam' and not adj or k=='East-anchor' and not adj:return 'Seam','West' if x<0 else 'East'
 if len(adj)>1:return 'Partition','Shared'
 if not adj:
  if k.startswith('WC'):return 'Partition','Service'
  if k=='Entry-A' and j<=8:return 'Return','A'
  if k=='West-anchor':return 'Return','D'
  if k=='Entry-A' and j in (9,10,11,12):return 'Boundary','North'
  if k.startswith('Rear-door'):return 'Partition','Back of house'
  return 'Partition','Service'
 # The two cuts of the main gallery, the food court, and the side returns.
 if u in ('420','418','Court-corner','260','261','262','264','266','270','272','402','406'):
  if u=='272' and y==Y:return 'Partition','Service'
  return 'Front','Food'
 if u in ('412','414','408') and x>=-19.375:return 'Front','Food'
 if u in ('Piccadilly','274') and x==X and -10<x<11:return 'Front','North'
 if u=='Palais-Royal' and y==Y==-25:return 'Front','Palais'
 if x==X and x in (-189.125,-169.625) and max(y,Y)<0:return 'Front' if u in ('512','506','502') else 'Return','C'
 if x==X and x in (250.125,250.75,270.25) and max(y,Y)<0:return 'Front','B'
 if y==Y and y in (-26.625,-15.375,-15.875,15.25,27.125,45,29.75,15.625,-.5,-17.625):
  return 'Front','West' if x<0 else 'East'
 if x==X and u in ('456','448','436','422','526','Old-Navy','246','258','532','534') and min(y,Y)>=-26.625 and max(y,Y)<=49.75:
  return 'Return','West' if x<0 else 'East'
 if k=='Restrooms' and y==Y==178.125 and x==99.75:return 'Front','Restrooms'
 if x==X and x in (400.75,-400.75,394.5,395.125):return 'Boundary','Anchor'
 if (y==Y and (y<=-177.24 or y==-161.04501 or y>259)) or x==X and (x>=390.5 or x==-379.75 and min(y,Y)>=180):
  return 'Boundary','South' if y<0 else 'North'
 return 'Partition','Service'
def schedule():
 rows=[]
 for n,(k,j,a,b,adj) in enumerate(edges(),1):
  kind,zone=rule(k,j,a,b,adj)
  rows.append(dict(no=n,source='Wall-'+k,part=j,units=' / '.join(adj),kind=kind,zone=zone,x1=a[0],y1=a[1],x2=b[0],y2=b[1],ft=round(math.dist(a,b),5)))
 return rows
def controls():
 # Face-to-face changes measured at every turn of the two traced passages.
 cs=units['Old-Navy'][1][0],units['512'][0][0]
 bs=units['460'][1][0],units['314'][0][0]
 assert cs==(-189.125,-169.625) and bs==(250.75,270.25)
 return dict(C=[*cs,-161.04501,-15.875],B=[*bs,-179.125,-17.625])
if __name__=='__main__':
 from collections import Counter
 rows=schedule()
 print(len(rows),Counter((r['kind'],r['zone']) for r in rows))
 print(controls())
 with (P.parents[1]/'exports'/'walls.csv').open('w') as file:
  out=csv.DictWriter(file,fieldnames=rows[0])
  out.writeheader();out.writerows(rows)
