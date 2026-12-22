"""Orthographic views just below door-head level, facing the occupied floor.
They reference the same objects as the perspective scenes. No meshes are cut.
"""
def planview(num,tag,title,p,w,wh,rot):
 sc=b.data.scenes.new(f'{num:02d}   Plan   /   '+title)
 for c in [court,site,G,main,exits,street,optic]:sc.collection.children.link(c)
 sc.unit_settings.system='IMPERIAL';sc.unit_settings.scale_length=.3048;sc.unit_settings.length_unit='FEET'
 d=b.data.cameras.new(tag+'   /   orthographic section')
 cam=link(optic,'Section   /   '+tag,d,(*p,6.52))
 cam.rotation_euler.z=rad(rot);d.type='ORTHO';d.sensor_fit='HORIZONTAL'
 d.ortho_scale=w;d.clip_start=.012;d.clip_end=700;d.passepartout_alpha=1
 sc.camera=cam
 sc.world=worlds['day']
 sc.render.engine='BLENDER_WORKBENCH'
 sh=sc.display.shading;sh.light='STUDIO';sh.color_type='MATERIAL'
 sh.show_cavity=True;sh.cavity_type='BOTH';sh.show_object_outline=True
 sh.object_outline_color=(.09,.113,.129)
 sc.display.render_aa='16'
 sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=.57
 sc.render.resolution_x,sc.render.resolution_y=wh;sc.render.resolution_percentage=100
 sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
 sc.render.filepath='//stills/'+tag+'.png'
 sc['Cut']=tag;sc['Cut elevation ft']=6.508;sc['Light']='Workbench'
 sc['Orientation']='Food court to the right' if rot else 'Food court at top'
 sc['Guide']='Move the camera above or below counter height to inspect other levels.'
planview(29,'Concourse plan','Palais Royal to A',(.5,116),334,(3340,1240),90)
planview(30,'Mall plan','South to north',(0.,45.),858,(3432,2136),0)
