"""Read the M/Z-only Northwest vector trace in its original planar coordinate system."""
from pathlib import Path
from xml.etree import ElementTree as ET
P=Path(__file__).resolve().parent
def read(which):
 path=P.parents[1]/'plans'/f'Northwest-{which}.svg'
 root=ET.parse(path).getroot()
 assert root.attrib['viewBox']=='0 0 292608 164592'
 paths={}
 for elem in root.findall('.//{*}path'):
  parts=elem.attrib['d'].split('M')[1:]
  paths[elem.attrib['id'].split('-',1)[1]]=[
   [(round(float(u)/304.8-480,5),round(300-float(v)/304.8,5)) for u,v in (pair.split(',') for pair in seq.strip('Z').split())] for seq in parts]
 return paths
units={k:seq[0] for k,seq in read('Units').items()}
walls=read('Walls')
pr=units['Palais-Royal']
assert abs(pr[1][0]-pr[0][0]-80)<.001
if __name__=='__main__':
 print(len(units),len(walls))
 for k,v in units.items():
  if any(-92<x<92 and -40<y<131 for x,y in v):print(k,v)
