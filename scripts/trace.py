"""Regenerate the three SVG drawings in exports from the digitized plan."""
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
survey=root/'plans'/'survey'
out=root/'exports'
out.mkdir(exist_ok=True)
M=json.loads((survey/'mapping.json').read_text())['pixel_to_feet']
def mapxy(p):
 x,y,w=[a*(p[0]+110)+b*(p[1]+330)+c for a,b,c in M]
 return x/w,y/w
shapes={};edges=[];points=set()
for line in (survey/'trace.txt').read_text().splitlines():
 if line.startswith('#'):continue
 name,*v=line.split();v=list(map(int,v));p=[tuple(v[:2])]
 for i,t in enumerate(v[2:]):
  q=list(p[-1]);q[(i+('*' in name))%2]=t
  if tuple(q)!=p[-1]:p.append(tuple(q))
 if not name.startswith('+'):p.append(p[0])
 shapes[name]=p;points.update(p)
 for a,b in zip(p,p[1:]):
  assert a[0]==b[0] or a[1]==b[1],name
  edges.append((name,*sorted([a,b])))
def on(a,b,p):return all(l<=m<=h for l,m,h in zip(a,p,b))
pos={p:list(mapxy(p)) for p in points}
for d in range(2):
 groups={p:{p} for p in points}
 for n,a,b in edges:
  if a[d]!=b[d]:continue
  g=set().union(*(groups[p] for p in points if on(a,b,p)))
  for p in g:groups[p]=g
 for g in set(map(frozenset,groups.values())):
  u=min(g,key=lambda p:p[1-d]);v=max(g,key=lambda p:p[1-d])
  value=round((mapxy(u)[d]+mapxy(v)[d])*4)/8
  for p in g:pos[p][d]=value
print('Old Navy',pos[230,564],pos[524,564],pos[524,819])
# enforce legible frontage

for p in points:
 if p[0]==524:pos[p][0]=pos[230,564][0]+160
for p in points:
 if p[0]==1482:pos[p][0]=pos[1299,510][0]+102.33
 if p[0]==1141:pos[p][0]=pos[1043,485][0]+54
 if p[1]==281:pos[p][1]=pos[526,458][1]+100.79
 if p[1]==819:pos[p][1]=pos[524,564][1]-145.67
 if p[0]==945:pos[p][0]=pos[799,581][0]+80
def xy(p):
 x,y=pos[p];return (x+480)*304.8,(300-y)*304.8
def path(p,closed=False):
 return 'M'+' '.join('%.2f,%.2f'%xy(q) for q in p)+('Z' if closed else '')
head='<svg xmlns="http://www.w3.org/2000/svg" width="292608mm" height="164592mm" viewBox="0 0 292608 164592">\n'
def write(file,body):(out/(file+'.svg')).write_text(head+body+'</svg>\n')
seen=set();lines={};areas='';labels=''
for n,a,b in edges:
 seq=sorted(p for p in points if on(a,b,p))
 for u,v in zip(seq,seq[1:]):
  if (u,v) in seen:continue
  seen.add((u,v));lines.setdefault(n,[]).append((u,v))
def clean(n):return n.strip('+*').replace('_','-')
walls=''
for n,a,b,c in [('420',(816,454),(816,442),(829,442)),('Court_corner',(934,454),(934,442),(919,442))]:
 p=shapes[n]
 p.remove(b)
 lines[n]=[e for e in lines[n] if b not in e]+[(a,c)]
for n,s in lines.items():
 walls+=f'<path id="Wall-{clean(n)}" d="'+''.join(path(e) for e in s)+'"/>\n'
walls='<g fill="none" stroke="#152f43" stroke-width="255" stroke-linecap="square">'+walls+'</g>\n'
write('Northwest-Walls',walls)
for n,p in shapes.items():
 if n.startswith('+'):continue
 areas+=f'<path id="Unit-{clean(n)}" d="{path(p[:-1],True)}"/>\n'
 x,y=zip(*map(xy,p));w,h=max(x)-min(x),max(y)-min(y)
 t={'Studio_44':'Studio 44','Office_Max':'Office Max','Old_Navy':'Old Navy','Palais_Royal':'Palais Royal','Cicis':"CiCi’s",'Piccadilly':'Piccadilly','Annex':'','454S':'454'}.get(n,n if n[0].isdigit() else '')
 if n.startswith('K_'):t=n[2:] if n!='K_Wireless' else 'WS'
 if not t:continue
 cx,cy=(min(x)+max(x))/2,(min(y)+max(y))/2
 if n in ('Palais_Royal','Office_Max','Piccadilly','Studio_44','550','462','302','436','248','274','524','324','246','502','306','226','422','238','408'):
  cx,cy=xypos=[(a+480)*304.8 if i==0 else (300-a)*304.8 for i,a in enumerate(mapxy(dict(Palais_Royal=(934,712),Office_Max=(1300,159),Piccadilly=(713,135),Studio_44=(286,193),**{'550':(1258,625),'462':(1245,821),'302':(1400,800),'436':(477,348),'248':(1090,396),'274':(969,189),'524':(750,633),'324':(1519,653),'246':(1185,436),'502':(586,787),'306':(1398,760),'226':(1515,368),'422':(764,391),'238':(1390,406),'408':(790,274)})[n]))]
 size=min(3700 if len(t)>4 else 1500,w/(len(t)*.74),h*.46)
 if n=='456':cx=xy((195,489))[0]-1650;size=1100
 if n=='500':cx-=600;cy-=950;size=1250
 if n=='175':cx-=1800
 if n=='533W':t='532';size=1300
 if n=='532':t='531'
 labels+=f'<text x="{cx:.1f}" y="{cy+size*.34:.1f}" font-size="{size:.0f}">{t}</text>\n'
write('Northwest-Units','<g fill="#c9dfdf" stroke="#183347" stroke-width="160">'+areas+'</g>')
write('Northwest-Plan','<rect width="292608" height="164592" fill="#f9faf6"/><g fill="#e1eceb">'+areas+'</g>'+walls+'<g font-family="Helvetica,Arial" fill="#183347" text-anchor="middle">'+labels+'''<text transform="translate(10100 88000) rotate(-90)" font-size="3300">JCPenney</text><text transform="translate(279000 88000) rotate(-90)" font-size="3300">Foley’s</text></g>
<g font-family="Helvetica,Arial" fill="#183347"><text x="56000" y="155000" font-size="5000" font-weight="bold">Northwest Mall</text><text x="56000" y="160000" font-size="2300">HOUSTON, TX   /   LEASING PLAN   ·   APPROXIMATE</text><path d="M212000 151000v-1300h15240v1300h15240v-1300h-15240" stroke="#183347" stroke-width="200" fill="none"/><text x="212000" y="155000" font-size="2400">0</text><text x="226000" y="155000" font-size="2400">50</text><text x="240000" y="155000" font-size="2400">100 ft</text></g>''')
print(len(seen),areas.count('path'))
