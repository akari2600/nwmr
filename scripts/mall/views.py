"""Named static scenes for plan checks and matched stills. No new timeline keys."""
def inspect_clear():
 b.context.view_layer.update()
 dg=b.context.evaluated_depsgraph_get()
 for x,y,z,q in [(.5,34,5,202),(1.96,36,1,200),(-1.4,36,5,200),(.5,231,5,-198),(-178,-163,4,165),(263.4,-186,4,186),(-375,0,5,760)]:
  ok,pt,_,idx,hit,_=S.ray_cast(dg,(x,y,z),(0,1,0) if q>0 else (0,-1,0),distance=abs(q))
  if x==-375:ok,pt,_,idx,hit,_=S.ray_cast(dg,(x,y,z),(1,0,0),distance=760)
  print('First surface from',(x,y,z),'to',q,hit.name if ok else 'clear',tuple(round(v,2) for v in pt),flush=True)
 for x,y in [(-2,120.6),(4,117.25),(2.15,121),(4,126.5),(0,127.25)]:
  ok,pt,_,idx,hit,_=S.ray_cast(dg,(x,y,6),(0,0,1),distance=80)
  print('Overhead',(x,y),hit.name if ok else 'clear',tuple(round(v,2) for v in pt),flush=True)
inspect_clear()
S.name='00   Center court study'
camData=dict(cfg['cameras'])
def custom(k,pos,aim,mm,wh=[1800,1080]):
 camData[k]=dict(center=pos,aim=aim,lens=mm,wh=wh)
custom('From A',(1.1,223,5.3),(.5,106,5.5),38)
custom('Dining',(-4.12,102.21,4.98),(2.74,126.4,12.64),13.9)
custom('South',(-1,133,5.36),(.0,103,10.5),16.2)
custom('To A',(-1.3,83,5.5),(.5,121,9.35),19.75)
custom('B front',(254.5,-220,4.76),(260.5,-182,10.4),34.6,[1440,1190])
custom('C hall',(-181.25,-157,5.35),(-178.5,-126,5.08),19.5)
custom('A porch',(-27.65,295,5.2),(.5,249,13.1),25.1,[1600,1190])
custom('Palais',(3,45.5,5.6),(4,-24,12.4),19.25)
custom('Court',(-32,10,6.4),(2,15.7,14.2),13.3)
custom('Roof',(110,365,132),(.5,155,13),34,[1760,1200])
custom('West crossing',(-179.275,-24.7,5.45),(-163.5,4.5,5.9),18.5)
custom('East crossing',(258.,-26.45,5.45),(272.,-.5,9.49),17.0)
custom('Arcade',(245.2,-3.3,5.5),(281.,-.22,10.),19.95)
def makecam(key):
 item=camData[key]
 d=b.data.cameras.new(key+'   /   still')
 cam=link(optic,'View   /   '+key,d,item['center'])
 d.sensor_fit='HORIZONTAL';d.sensor_width=36;d.clip_start=.04;d.clip_end=5000;d.passepartout_alpha=1
 if 'rotation' in item:
  d.lens=item['f']*36/item['wh'][0]
  cam.rotation_euler=(Matrix(item['rotation']).transposed()@Matrix.Diagonal((1.,-1.,-1.))).to_euler()
  if item.get('time') is not None:cam['Source second']=float(item['time'])
 else:
  d.lens=item['lens'];cam.rotation_euler=(V(item['aim'])-cam.location).to_track_quat('-Z','Y').to_euler()
 cam['Picture size']=' × '.join(str(v) for v in item['wh'])
 return cam
cams={k:makecam(k) for k in camData}
def newlight(n,which):
 w=S.world.copy();w.name='Sky   /   '+n
 w.node_tree.nodes.get('Background').inputs[1].default_value=dict(day=.51,dusk=.245,night=.018)[which]
 sky_texture(w,which)
 return w
worlds={k:newlight(n,k) for k,n in [('day','Afternoon'),('dusk','Dusk'),('night','Evening')]}
def lightRig(name,direction,power,col,angle):
 data=b.data.lights.new(name,'SUN');data.energy=power;data.color=col;data.angle=rad(angle)
 o=b.data.objects.new(name,data)
 o.location=V(direction)*200;o.rotation_euler=(-V(direction)).to_track_quat('-Z','Y').to_euler()
 return o
suns={'day':lightRig('Late afternoon   /   north entrance',(.852,.651,.387),5.85,(1,.632,.328),1.28),
      'dusk':lightRig('Low sun   /   C',(.3,-.84,.43),.71,(1,.81,.65),9.5)}
scenes={}
def inspect(key,num,title,mode):
 sc=b.data.scenes.new(f'{num:02d}   '+title)
 for collection in [court,site,G,main,exits,street,optic]:
  sc.collection.children.link(collection)
 sc.unit_settings.system='IMPERIAL';sc.unit_settings.scale_length=.3048;sc.unit_settings.length_unit='FEET'
 sc.world=worlds[mode]
 if mode in suns:sc.collection.objects.link(suns[mode])
 sc.camera=cams[key]
 sc.render.engine='CYCLES';sc.render.film_transparent=False
 sc.render.resolution_x,sc.render.resolution_y=camData[key]['wh']
 sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
 sc.render.image_settings.color_mode='RGB';sc.render.image_settings.color_depth='8'
 sc.render.filepath='//stills/'+key+'.png'
 sc.cycles.samples=40;sc.cycles.use_denoising=True;sc.cycles.use_adaptive_sampling=True
 sc.cycles.adaptive_threshold=.031;sc.cycles.max_bounces=7;sc.cycles.diffuse_bounces=4
 sc.cycles.glossy_bounces=4;sc.cycles.transparent_max_bounces=10
 sc.cycles.sample_clamp_indirect=5;sc.cycles.use_light_tree=True
 sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
 sc.view_settings.exposure=.05 if mode=='day' else .12
 sc['View']=key;sc['Light']=mode;sc['Coordinate system']='1 BU = 1 ft, +X toward Foley’s, +Y toward Entrance A'
 scenes[key]=sc
for i,(key,title,mode) in enumerate([
 ('Dining','Food court   /   Circular skylight','day'),('Rotunda','Montage   /   00m18.0s','day'),('North axis','Montage   /   From stage','day'),('From A','A   /   Looking into mall','day'),('A','A   /   Food court Entrance','day'),('C','C   /   Southwest','dusk'),('B','B   /   Southeast','night'),('Sign','B   /   Lettering','night'),('Directory','B   /   Directory','night'),('Threshold','B   /   Threshold','night'),('B front','B   /   Elevation','night'),('C hall','C   /   From door','dusk'),('A porch','A   /   Oblique','day'),('East stalls','Montage   /   00m17.4s','day'),('West stalls','Montage   /   00m18.6s','day'),('South','Dining room   /   Facing stage','day'),('To A','Food court   /   Facing A','day'),('Palais','Palais Royal   /   From north','night'),('Court','Center court   /   Daylight','day'),('Roof','Lanterns   /   From above A','day'),('Green counter','East   /   00m16.7s','day'),('West return','West   /   00m19.0s','day'),('North elevation','A   /   Drone elevation','day'),('North approach','A   /   Drone approach','day'),('North roofs','Roof   /   Paired lanterns','day'),('West crossing','C   /   Gallery junction','day'),('East crossing','B   /   Gallery junction','day'),('Arcade','East   /   Long skylight','day')],1):
 inspect(key,i,title,mode)
module('plans')
b.context.window.scene=scenes['Dining']
for screen in b.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   sp=area.spaces.active;sp.use_local_camera=False;sp.camera=cams['Dining'];sp.overlay.show_overlays=False
   sp.clip_start=.04;sp.clip_end=5000
   sp.shading.type='SOLID';sp.shading.light='STUDIO';sp.shading.color_type='MATERIAL'
   sp.shading.show_cavity=True;sp.shading.cavity_type='WORLD'
   sp.region_3d.view_location=(.5,119.625,6);sp.region_3d.view_distance=22
   sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=7
# The distributed model uses procedural materials and camera poses only.
if not draft:
 for t in b.data.texts:
  if not t.name.startswith('Archive'):t.name='Archive • '+t.name
 for path0 in [ROOT/'docs'/'field-notes.md',*[SURVEY/fn for fn in
    ('north-dimensions.csv','apertures.csv','rim.csv','sensitivity.csv')]]:
  note=b.data.texts.load(str(path0),internal=True)
  if path0.name=='field-notes.md':
   note.name='00    Field notes.md'
   for screen in b.data.screens:
    for area in screen.areas:
     if area.type=='TEXT_EDITOR':area.spaces.active.text=note
 b.context.preferences.filepaths.save_version=0
 # Do not retain the workstation's file-browser directory in the public project.
 for screen in b.data.screens:
  for area in screen.areas:
   for space in area.spaces:
    if space.type=='FILE_BROWSER' and space.params:
     space.params.directory=b'//'
     space.params.filename=''
 b.ops.file.make_paths_relative()
 assert not list(b.data.images) and not b.data.sounds and not b.data.movieclips
 b.ops.wm.save_as_mainfile(filepath=str(OUT/'Northwest Mall.blend'),compress=True)
for key in args:
 if key not in scenes:continue
 sc=scenes[key];b.context.window.scene=sc
 if draft:
  w,h=camData[key]['wh'];fac=min(845/max(w,h),1)
  sc.render.resolution_x,sc.render.resolution_y=round(w*fac),round(h*fac)
  sc.cycles.samples=5;sc.cycles.max_bounces=4;sc.cycles.diffuse_bounces=2
  sc.render.filepath=str(temporary/(key+'.png'))
 else:sc.render.filepath=str(OUT/(key+'.png'))
 b.ops.render.render(write_still=True,scene=sc.name)
