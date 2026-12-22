"""Thin sheet glass and an adjustable south Texas sky. Only affects the new copy."""
def thin_sheet(m):
 # A single polygon has air on both sides. Evaluate air–glass Fresnel on both faces
 # to avoid total internal reflection in the upward view from the concourse.
 n=m.node_tree.nodes;lk=m.node_tree.links.new
 a=n.new('ShaderNodeNewGeometry');a.location=(-980,580)
 k=n.new('ShaderNodeMath');k.location=(-683,520);k.operation='MULTIPLY_ADD'
 k.label='Invert IOR on back faces'
 k.inputs[1].default_value=1/1.51-1.51;k.inputs[2].default_value=1.51
 lk(a.outputs['Backfacing'],k.inputs[0]);lk(k.outputs[0],n['Fresnel'].inputs['IOR'])
 m.diffuse_color=(.588,.641,.67,.25)
thin_sheet(glass)
def sky_texture(w,mode):
 if mode=='night':return
 nt=w.node_tree;n=nt.nodes;lk=nt.links.new
 bg=n['Background']
 def node(name,x,y):
  k=n.new(name);k.location=(x,y);return k
 # A more saturated sky at the zenith, low haze at the horizon.
 sky=n['Color Ramp'].color_ramp
 for e,col,position in zip(sky.elements,[(.17,.17,.19),(.33,.48,.62),(1.12,1.46,1.82),(.398,.712,1.18),(.153,.391,.865)],[0,.45,.498,.544,.82]):
  e.color=(*col,1);e.position=position
 if mode=='dusk':
  for e,col in zip(sky.elements,[(.31,.24,.25),(.8,.67,.72),(2.2,2.35,3.88),(1.15,1.52,2.4),(.35,.69,1.43)]):e.color=(*col,1)
 coord=n['Texture Coordinate']
 # A projected horizontal plane gives cloud scale that recedes with the horizon.
 nr=node('ShaderNodeVectorMath',-1320,-520);nr.operation='SCALE';nr.inputs[3].default_value=-1
 lk(coord.outputs['Normal'],nr.inputs[0])
 xyz=node('ShaderNodeSeparateXYZ',-1110,-660);lk(nr.outputs[0],xyz.inputs[0])
 a=node('ShaderNodeMath',-950,-604);a.operation='MAXIMUM';a.inputs[1].default_value=.018;lk(xyz.outputs['Z'],a.inputs[0])
 rec=node('ShaderNodeMath',-757,-615);rec.operation='DIVIDE';rec.inputs[0].default_value=1.;lk(a.outputs[0],rec.inputs[1])
 mixdepth=node('ShaderNodeMath',-543,-830);mixdepth.operation='MULTIPLY_ADD';mixdepth.inputs[1].default_value=.39;mixdepth.inputs[2].default_value=5.37;lk(rec.outputs[0],mixdepth.inputs[0])
 point=node('ShaderNodeVectorMath',-493,-460);point.operation='SCALE';lk(mixdepth.outputs[0],point.inputs[3]);lk(nr.outputs[0],point.inputs[0])
 noise=node('ShaderNodeTexNoise',-282,-428);noise.inputs['Scale'].default_value=.863;noise.inputs['Detail'].default_value=7;noise.inputs['Roughness'].default_value=.642
 lk(point.outputs[0],noise.inputs['Vector'])
 ramp=node('ShaderNodeValToRGB',-57,-416)
 lk(noise.outputs[0],ramp.inputs[0])
 for e,t,v in zip(ramp.color_ramp.elements,[.45,.628],[.0,.774]):
  e.position=t;e.color=(v,v,v,1)
 ramp.color_ramp.interpolation='EASE'
 col=node('ShaderNodeValToRGB',-116,-726);lk(noise.outputs[0],col.inputs[0])
 for e,t,v in zip(col.color_ramp.elements,[.481,.677],[(.48,.64,.883,1),(2.17,1.941,1.801,1)]):
  e.position=t;e.color=v
 fade=node('ShaderNodeMapRange',234,-644);fade.inputs[1].default_value=-.005;fade.inputs[2].default_value=.055
 lk(xyz.outputs['Z'],fade.inputs[0])
 factor=node('ShaderNodeMath',424,-335);factor.operation='MULTIPLY';lk(ramp.outputs['Color'],factor.inputs[0]);lk(fade.outputs[0],factor.inputs[1])
 mix=node('ShaderNodeMixRGB',664,54);lk(factor.outputs[0],mix.inputs[0]);lk(n['Color Ramp'].outputs[0],mix.inputs[1]);lk(col.outputs['Color'],mix.inputs[2])
 lk(mix.outputs[0],bg.inputs[0]);bg.location=(870,54);n['World Output'].location=(1100,54)
