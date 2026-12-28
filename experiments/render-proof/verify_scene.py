"""Run after reopening the saved file in another process."""
import bpy, json
from bpy_extras.object_utils import world_to_camera_view
from pathlib import Path

s=bpy.context.scene
names=['Travel','Body','Look',s.camera.name]+[j+d for j in ('Shoulder','Elbow','Hip','Knee','Ankle') for d in ('-1','1')]
assert s.render.engine=='CYCLES' and s.cycles.device=='CPU'
assert all(s.objects[n].animation_data.action for n in names)
assert all(s.objects['Knee'+d].parent==s.objects['Hip'+d] and
           s.objects['Elbow'+d].parent==s.objects['Shoulder'+d] for d in ('1','-1'))
parts=[o for o in s.objects['Travel'].children_recursive if o.type=='MESH']
tracks={n:[] for n in names}
bounds=[]
elbow_world=set()
for f in range(1,181):
    s.frame_set(f)
    elbow_world.add(tuple(round(v,5) for v in s.objects["Elbow-1"].matrix_world.translation))
    for n in names:
        o=s.objects[n]
        tracks[n].append([round(t,5) for t in (*o.location,*o.rotation_euler)])
    for o in parts:
        for v in o.bound_box:
            pt=world_to_camera_view(s,s.camera,o.matrix_world @ __import__('mathutils').Vector(v))
            assert pt.z>0
            bounds.append((pt.x,pt.y))
variation={n:len(set(map(tuple,t))) for n,t in tracks.items()}
assert all(c>1 for name,c in variation.items() if name!="Elbow-1"), variation
assert len(elbow_world)>1
margin=min(min(q,1-q) for pair in bounds for q in pair)
assert margin>0
report=dict(left_elbow_world_positions=len(elbow_world),parts=len(parts),mesh_count=sum(o.type=='MESH' for o in s.objects),
            margin=margin,distinct_local_poses=variation,
            samples={n:t[::15]+[t[-1]] for n,t in tracks.items()})
Path('rig.json').write_text(json.dumps(report,indent=2))
print('Rig verified',margin,variation)
