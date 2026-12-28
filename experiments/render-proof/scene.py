"""Create an independent jointed workshop test dummy in Blender 4.3."""
import os
import bpy as b
from math import sin, cos, pi, radians, atan2, acos, hypot
from mathutils import Vector

b.ops.wm.read_factory_settings(use_empty=True)
s = b.context.scene
r = s.render
r.engine = 'CYCLES'
s.cycles.device = 'CPU'
s.cycles.samples = 1
s.cycles.max_bounces = 0
s.cycles.use_denoising = False
s.cycles.pixel_filter_type = 'BOX'
r.use_persistent_data = True
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080,1920,100
r.fps = 30
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGB'
r.image_settings.compression = 12
s.frame_end = 180
b.context.preferences.filepaths.save_version = 0
s.view_settings.view_transform = 'Standard'
colors = dict(ink='132336', joint='30475D', gold='FFAC26', trim='FFE082',
              shell='FFF4DB', glow='64FFF1', red='F45238', floor='79B7BB',
              wall='317087', shadow='21485F', strip='AFE4D9')
b.ops.object.light_add(type='SUN',location=(-4,-4,7))
sun=b.context.object
sun.data.energy, sun.data.angle = 2.65, 0
sun.rotation_euler = (radians(26),radians(-28),0)

mats = {}
for name, code in colors.items():
    m = b.data.materials.new(name)
    m.use_nodes = True
    m.cycles.emission_sampling = 'NONE'
    rgb = [(v/255)**2.2 for v in bytes.fromhex(code)]
    m.diffuse_color = (*rgb,1)
    nodes, link = m.node_tree.nodes, m.node_tree.links.new
    # Bake the key direction into a noise-free wrapped Lambert material.
    normal = nodes.new('ShaderNodeNewGeometry')
    key = nodes.new('ShaderNodeVectorMath')
    key.operation = 'DOT_PRODUCT'
    key.inputs[1].default_value = sun.rotation_euler.to_matrix() @ Vector((0,0,1))
    link(normal.outputs['Normal'],key.inputs[0])
    shade = nodes.new('ShaderNodeMath')
    shade.operation = 'MULTIPLY_ADD'
    shade.inputs[1].default_value = sun.data.energy * .22
    shade.inputs[2].default_value = .72
    link(key.outputs['Value'],shade.inputs[0])
    fill = nodes.new('ShaderNodeEmission')
    fill.inputs[0].default_value = (*rgb,1)
    link(shade.outputs[0],fill.inputs[1])
    link(fill.outputs[0],nodes.get('Material Output').inputs[0])
    mats[name] = m

def place(o,name,pos,parent):
    o.name, o.parent, o.location = name,parent,pos
    return o

def pivot(name,pos,parent=None):
    b.ops.object.empty_add(type='PLAIN_AXES',radius=.12)
    return place(b.context.object,name,pos,parent)

def box(name,pos,dims,mat,parent=None,edge=.04):
    b.ops.mesh.primitive_cube_add(size=1)
    o = b.context.object
    o.dimensions = dims
    b.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if edge:
        bevel = o.modifiers.new('Edge','BEVEL')
        bevel.width, bevel.segments = min(edge,min(dims)*.45), 4
        bevel.harden_normals = True
    o.data.materials.append(mats[mat])
    return place(o,name,pos,parent)

box('Apron',(0,0,-.1),(50,50,.2),'floor')
box('Hangar',(0,5,5),(60,.4,12),'wall')
for x in range(-10,11,2):
    box('Panel',(x,4.76,3),(1.97,.12,6),'shadow')
    box('Panel inset',(x,4.68,3),(1.86,.12,5.9),'wall')
    box('Work light',(x,4.6,3.65),(1.3,.04,.11),'glow')
for side in (-1,1):
    box('Lane',(side*1.43,0,.002),(.07,18,.004),'shell')
    for i in range(-5,5):
        box('Tick',(side*1.25,i,.003),(.18,.05,.006),'strip')
    for i in range(2):
        x,y = side*(1.98+i*.98),2.6
        box('Case',(x,y,.44),(.91,.9,.88),'joint',edge=.08)
        box('Lid',(x,y,.86),(.94,.93,.15),'gold')
        box('Handle',(x,y-.46,.58),(.4,.05,.09),'shell')
box('Threshold',(0,3.4,.003),(3,.12,.006),'shell')
root=pivot('Travel',(0,0,0))
b.ops.mesh.primitive_cylinder_add(vertices=64,radius=1,depth=.003)
pad=place(b.context.object,'Contact',(0,0,.006),root)
pad.scale=(.91,.52,1)
pad.data.materials.append(mats['wall'])
body=pivot('Body',(0,0,0),root)
box('Torso',(0,0,.48),(1.04,.66,.97),'gold',body,.14)
box('Battery',(0,.39,.52),(.79,.28,.67),'joint',body,.08)
box('Bib',(0,-.329,.54),(.72,.09,.48),'shell',body,.07)
box('Meter',(0,-.382,.56),(.45,.04,.21),'ink',body)
for i in range(3):
    box('Charge',(-.13+.13*i,-.41,.56),(.084,.024,.117),'glow',body)
box('Collar',(0,0,1),(.55,.52,.18),'joint',body)
head=pivot('Look',(0,0,1.04),body)
box('Helmet',(0,0,.48),(1.4,1,.99),'shell',head,.21)
box('Glass',(0,-.44,.46),(1.24,.28,.67),'ink',head,.136)
box('Stem',(-.38,0,1.034),(.056,.056,.26),'joint',head)
box('Beacon',(-.38,0,1.19),(.18,.18,.18),'red',head,.08)
limbs=[]
for d in (-1,1):
    box('Eye',(.244*d,-.59,.48),(.122,.055,.258),'glow',head)
    box('Ear',(.7*d,0,.48),(.16,.48,.5),'gold',head,.075)
    a=pivot('Shoulder'+str(d),(.67*d,0,.81),body)
    box('Arm',(0,0,-.185),(.32,.45,.47),'shell',a,.075)
    e=pivot('Elbow'+str(d),(0,0,-.46),a)
    box('Flex',(0,0,0),(.26,.32,.23),'joint',e)
    box('Cuff',(0,0,-.24),(.35,.44,.38),'gold',e,.07)
    box('Glove',(0,-.024,-.49),(.32,.37,.24),'ink',e,.08)
    h=pivot('Hip'+str(d),(.286*d,0,0),root)
    box('Thigh',(0,0,-.24),(.404,.48,.5),'joint',h,.065)
    k=pivot('Knee'+str(d),(0,0,-.52),h)
    box('Shin',(0,0,-.264),(.436,.5,.44),'shell',k,.08)
    f=pivot('Ankle'+str(d),(0,0,-.52),k)
    box('Boot',(0,-.091,-.038),(.49,.74,.31),'ink',f,.08)
    box('Sole',(0,-.091,-.17),(.5,.75,.075),'red',f)
    limbs.append((a,e,h,k,f))
b.ops.object.camera_add()
cam=s.camera=b.context.object
cam.data.lens=55

def smooth(x):
    t=max(0,min(1,x))
    return t*t*(3-2*t)

def pose(obj,rot,pos=None):
    obj.rotation_euler=rot
    obj.keyframe_insert('rotation_euler',frame=n)
    if pos is not None:
        obj.location=pos
        obj.keyframe_insert('location',frame=n)

for n in range(1,181):
    step=min(6,max(0,(n-31)/15))
    t=step%1
    walk=sin(pi*t)
    y=1.8-.58*step
    z=1.18+.048*walk**2
    wave=smooth((n-121)/20)
    oscillate=sin((n-141)*pi/10)*smooth((n-140)/6)*smooth((175-n)/10)
    phase=cos(pi*step)*smooth(step)*smooth(6-step)
    pose(root,(0,0,0),(0,y,z))
    pad.location.z=.006-z
    pad.keyframe_insert('location',frame=n)
    pose(body,(0,0,.085*phase),(0,0,.018*sin(n*pi/23)))
    pose(head,(.045*sin(n*.15),-.11*wave,.14-.27*smooth(n/130)))
    for i,(a,e,h,k,f) in enumerate(limbs):
        d=2*i-1
        lift=wave*i
        pose(a,(.55*d*phase+.19*lift,-d*(.093+1.14*lift),0))
        pose(e,(.21*(1-lift),-lift*(.99+.46*oscillate),0))
        # Each planted foot stays in world space through the opposite swing.
        j=int(step)
        swing=(j%2==i and j<6)
        start=max(0,j-.5) if swing else (0 if not j else j+.5)
        end=min(6,j+1.5)
        progress=start+(end-start)*smooth(t) if swing else min(6,start)
        dy=.58*(step-progress)
        dz=z-.2075-(.17*walk**2 if swing else 0)
        bend=acos(min(1,hypot(dy,dz)/1.04))
        angle=atan2(dy,dz)
        pose(h,(angle-bend,0,0))
        pose(k,(2*bend,0,0))
        pose(f,(-angle-bend,0,0))
    orbit=smooth((n-1)/166)
    pos=Vector((5.2-7.4*orbit,y-8.96+.83*orbit,3.82-1.42*orbit))
    pose(cam,(Vector((.2*wave,y,1.75))-pos).to_track_quat('-Z','Y').to_euler(),pos)
s.frame_set(1)
b.ops.wm.save_as_mainfile(filepath=os.path.join(os.environ['PWD'],'dummy.blend'))
