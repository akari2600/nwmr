# Scene setup and render views. Executed at the end of build.py.
bake_letters()
for old in list(S.timeline_markers):S.timeline_markers.remove(old)
views={}
def camera(n,p,aim=None,lens=24,mat=None,photo=None):
 data=b.data.cameras.new(n)
 o=link(cams,n,data,p)
 if mat is not None:
  data.lens=cfg['lens'][0]*36/1280
  o.rotation_euler=(Matrix(mat).transposed()@Matrix.Diagonal((1.,-1.,-1.))).to_euler()
 else:
  data.lens=lens
  o.rotation_euler=(V(aim)-V(p)).to_track_quat('-Z','Y').to_euler()
 data.clip_start=.035;data.clip_end=5000;data.passepartout_alpha=1
 if photo:
  o['Final Hour time (s)']=float(cfg['timings'][photo])
  o['Lens']='1256.813 px, f = 35.348 mm on 36 mm sensor.'
 return o
def view(n,key,cam):
 views[key]=cam
 S.timeline_markers.new('%02d  |  '%n+key,frame=n).camera=cam
view(1,'Court',camera('01 | Interior • both sides',(-32,10,6.4),(2,15.7,14.2),13.3))
view(2,'Food',camera('02 | Looking toward the food court',(3,-20.5,5.8),(0,35,12.5),18))
view(3,'Palais',camera('03 | Palais Royal & platform',(-6,46,5.45),(1,-12,12),19.5))
for j,(key,(p,matrix)) in enumerate(cfg['views'].items(),4):
 t=cfg['timings'][key]
 view(j,key,camera(f'{j:02} | {int(t//60):02}:{t%60:05.2f} • {key}',p,mat=matrix,photo=key))
view(13,'Zenith',camera('13 | Vertical section • crown',(0,15,4),(0,15,30),11.0))
view(14,'Front',camera('14 | Stage and wing',(-38,14.7,5.4),(0,15,11),18.5))
view(15,'Corner',camera('15 | At the planter',(-14,-17,6.1),(6,28,13.35),16.5))
view(16,'Crossing',camera('16 | Arcade crossing',(6.65,45,6.5),(-6,-13,12.7),18.8))
view(17,'Gallery',camera('17 | From the upper deck',(-7.4,4.8,7.95),(5,47,13.1),18.5))
S.frame_start=1;S.frame_end=len(views)
S.frame_set(1);S.camera=views['Court']
# Only numeric poses are used to restore the original survey camera.
cloud={k:np.array(v) for k,v in json.loads((SURVEY/'poses.json').read_text()).items()}
def pointset(name,verts,edges=()):
 me=b.data.meshes.new(name);me.from_pydata(verts,edges,[]);me.update()
 obj=link(point,name,me,(0,0,0))
 obj.hide_render=True;obj.show_in_front=True;obj.display_type='WIRE'
 return obj
ct=cloud['centers'];ts=cloud['times']
route=pointset('Final Hour   /   camera centers in sequence',ct.tolist(),[(i,i+1) for i in range(len(ct)-1) if ts[i+1]-ts[i]<.2])
route.data.attributes.new('seconds','FLOAT','POINT').data.foreach_set('value',ts.astype('f'))
point.hide_render=True
b.context.view_layer.update()
for c in [point,vectors]:
 b.context.view_layer.layer_collection.children[c.name].hide_viewport=True
def render_settings():
 S.render.engine='CYCLES'
 S.cycles.use_denoising=True
 S.cycles.max_bounces=7;S.cycles.diffuse_bounces=4;S.cycles.glossy_bounces=4
 S.cycles.transparent_max_bounces=8
 S.cycles.sample_clamp_indirect=5
 S.cycles.use_adaptive_sampling=True
 S.cycles.adaptive_threshold=.026
 S.cycles.samples=48
 S.cycles.use_light_tree=True
 S.cycles.use_guiding=False
 S.render.resolution_x,S.render.resolution_y=(1920,1080)
 S.render.resolution_percentage=100
 S.render.image_settings.file_format='PNG'
 S.render.image_settings.color_mode='RGB'
 S.view_settings.view_transform='AgX'
 S.view_settings.look='AgX - Medium High Contrast'
 S.view_settings.exposure=.12
 S.render.filepath='//renders/Interior.png'
 S.render.film_transparent=False
 S.render.use_persistent_data=True
render_settings()
for screen in b.data.screens:
 for a in screen.areas:
  if a.type=='VIEW_3D':
   sp=a.spaces.active
   sp.clip_start=.035;sp.clip_end=5000
   sp.overlay.show_overlays=False
   sp.shading.type='SOLID';sp.shading.light='STUDIO';sp.shading.color_type='MATERIAL'
   sp.shading.show_cavity=True;sp.shading.cavity_type='WORLD'
   sp.region_3d.view_location=(0,15,9);sp.region_3d.view_distance=37
   sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=4
   sp.camera=S.camera
for fn in [ROOT/'docs'/'court.md',SURVEY/'court-observations.txt',SURVEY/'court-checks.csv']:
 b.data.texts.load(str(fn),internal=True)
exec(compile((P/'track.py').read_text(),str(P/'track.py'),'exec'))
S['Scale']='1 BU = 1 ft. 80 ft Palais frontage verified on Unit-Palais-Royal.'
b.context.preferences.filepaths.save_version=0
if not draft:
 b.ops.wm.save_as_mainfile(filepath=str(OUT/'Center Court.blend'),compress=True)
if draft:
 S.render.resolution_x,S.render.resolution_y=896,504
 S.cycles.samples=6
 S.cycles.max_bounces=4;S.cycles.diffuse_bounces=2
for key in args:
 if key not in views:continue
 S.frame_set(list(views).index(key)+1);S.camera=views[key]
 if not draft:
  S.cycles.samples=40 if key in ['Court','Food','Palais','Stage','Vault','Marquee','Front'] else 28
  S.render.resolution_x,S.render.resolution_y=(1920,1080) if key not in cfg['timings'] else (1600,900)
 S.render.filepath=str(OUT/(key+'.png'))
 b.ops.render.render(write_still=True)
