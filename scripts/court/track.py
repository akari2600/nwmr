def film_bloom():
 # Low intensity fog glow, as in a handheld evening recording.
 nt=b.data.node_groups.new('Last hour • practical lights','CompositorNodeTree')
 S.compositing_node_group=nt
 S.render.use_compositing=True;S.render.compositor_device='CPU';S.render.compositor_denoise_device='CPU'
 nt.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
 inp=nt.nodes.new('CompositorNodeRLayers');inp.location=(-550,90)
 node=nt.nodes.new('CompositorNodeGlare');node.location=(-290,80)
 node.inputs['Type'].default_value='Fog Glow'
 node.inputs['Quality'].default_value='Medium'
 node.inputs['Threshold'].default_value=1.32
 node.inputs['Smoothness'].default_value=.23
 node.inputs['Strength'].default_value=.28
 node.inputs['Size'].default_value=.22
 out=nt.nodes.new('NodeGroupOutput');out.location=(85,80)
 nt.links.new(inp.outputs['Image'],node.inputs['Image']);nt.links.new(node.outputs['Image'],out.inputs['Image'])
film_bloom()
# Keyed camera positions at each recovered pose, four timeline frames apart.
# Frames 25–489 represent 04:35.00 to 04:54.33 at 24 fps.
shot=camera('TRACK   /   Final Hour 04:35.00 – 04:54.33',ct[0],mat=cloud['rotations'][0])
shot.rotation_mode='QUATERNION'
prev=None
S.render.fps=24;S.render.fps_base=1
for t,center,matx in zip(ts,ct,cloud['rotations']):
 if t<275 or t>294.334:continue
 num=25+round((t-275)*24)
 shot.location=center
 q=(Matrix(matx).transposed()@Matrix.Diagonal((1.,-1.,-1.))).to_quaternion()
 if prev and q.dot(prev)<0:q.negate()
 shot.rotation_quaternion=q;prev=q
 shot.keyframe_insert(data_path='location',frame=num)
 shot.keyframe_insert(data_path='rotation_quaternion',frame=num)
act=shot.animation_data.action
for layer in act.layers:
 for strip in layer.strips:
  for bag in strip.channelbags:
   for fcurve in bag.fcurves:
    for keyframe in fcurve.keyframe_points:keyframe.interpolation='LINEAR'
shot['Timing']='Timeline 25 + 24 × (video seconds − 275). Solved at 6 Hz. No interpolation across the cut.'
S.timeline_markers.new('TRACK  |  04:35 to 04:54.33',frame=25).camera=shot
for t,n in [(282,'Stage'),(285,'Lift'),(290,'Ribs • check')]:
 S.timeline_markers.new('0%d:%02d  |  '%(t//60,t%60)+n,frame=25+(t-275)*24)
S.frame_end=489;S.frame_set(1);S.camera=views['Court']
S['Navigation']='1–17 stills with 4–12 matched to source. Play 25–489 for the recovered approach. See docs/court.md.'
