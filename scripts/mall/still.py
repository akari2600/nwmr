"""Render named stills with Cycles using the saved fixed views.
Pass zero or more view keys after -- and optional --missing to resume.
"""
import bpy as b,sys,time,math
from pathlib import Path
P=Path(__file__).resolve().parents[2]/'exports'
(P/'stills').mkdir(exist_ok=True,parents=True)
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
missing='--missing' in args
preview='--preview' in args
keys=[k for k in args if not k.startswith('--')]
metal='--metal' in args
if metal:
 preferences=b.context.preferences.addons['cycles'].preferences
 preferences.compute_device_type='METAL'
 preferences.refresh_devices()
 print('Rendering with',[(d.type,d.name) for d in preferences.devices],flush=True)
 assert any(d.type=='METAL' for d in preferences.devices)
 for dev in preferences.devices:dev.use=(dev.type=='METAL')
scenes={sc['View']:sc for sc in b.data.scenes if sc.get('View')}
assert scenes and {'A','B','C','Rotunda','Dining','Court'}<=set(scenes)
start=time.time()
order=keys or list(dict.fromkeys(['Dining','Rotunda','A','B','C','From A','North roofs','North elevation','Court','South','East stalls','West stalls','North axis','Arcade','Directory','A porch','To A']+list(scenes)))
for i,key in enumerate(order,1):
 sc=scenes[key];out=P/'stills'/(key+'.png')
 if missing and out.is_file():
  from struct import unpack
  with out.open('rb') as f:wh=unpack('>II',f.read(24)[16:])
  if max(wh)>=1050:continue
 if metal:sc.cycles.device='GPU'
 b.context.window.scene=sc
 assert sc.camera and not sc.camera.animation_data
 r=sc.render
 w,h=r.resolution_x,r.resolution_y
 if key=='C':w,h=w*2,h*2
 elif h>w:w,h=900,1600
 elif w*9==h*16:w,h=1792,1008
 r.resolution_x,r.resolution_y=w,h;r.resolution_percentage=100
 r.image_settings.compression=26
 ishero=key in ('Dining','Rotunda','A','C','Court','From A','A porch','B','North roofs')
 sc.cycles.samples=48 if ishero else 34
 sc.cycles.adaptive_threshold=.031 if ishero else .038
 sc.cycles.adaptive_min_samples=6
 if preview:
  fac=845/max(w,h)
  w,h=round(w*fac),round(h*fac)
  r.resolution_x,r.resolution_y=w,h
  sc.cycles.samples=6;sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=3
 r.filepath=str(out.with_name('.'+key+('.preview.png' if preview else '.writing.png')))
 print(f'View {i} of {len(order)} • {key} • {w} × {h}',flush=True)
 b.ops.render.render(write_still=True,scene=sc.name)
 if not preview or not out.exists() or out.name=='Arcade.png' and out.stat().st_size<800000:Path(r.filepath).replace(out)
 else:Path(r.filepath).unlink()
 print(f'Finished {key} at {time.time()-start:.1f} s',flush=True)
