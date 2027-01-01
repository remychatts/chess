"""Build the Dragon and magic white pawn in the shared Blender file.

From the repository root:
    blender -b -P scripts/dragon_pawn.py
Pass -- --draft to render a smaller preview without saving the set.
"""

import sys
from math import cos, pi, sin
from pathlib import Path
from tempfile import NamedTemporaryFile

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
SET_FILE = ROOT / 'dragon-magic-chess.blend'
PAWN_SCENE = 'White pawn • Dragon and magic set'
QUEEN_SCENE = 'White queen • Dragon and magic set'
DRAFT = '--' in sys.argv and '--draft' in sys.argv[sys.argv.index('--') + 1:]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = PAWN_SCENE
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = .01
scene.unit_settings.length_unit = 'MILLIMETERS'

pawn = bpy.data.collections.new('White pawn • Bunny')
scene.collection.children.link(pawn)
sculpt = bpy.data.collections.new('Bunny | Porcelain sculpture')
pawn.children.link(sculpt)
studio = bpy.data.collections.new('Portrait studio')
scene.collection.children.link(studio)

# Retain the set's other portraits, and share the queen's turned foot geometry.
with bpy.data.libraries.load(str(SET_FILE)) as (source, target):
    target.scenes = [name for name in source.scenes if name != PAWN_SCENE]
queen = bpy.data.scenes[QUEEN_SCENE].collection.children['White queen • Elven sorceress']
queen_base = queen.children['01 • Turned pedestal']
base = bpy.data.collections.new('Bunny | 30 mm pedestal')
pawn.children.link(base)
for obj in queen_base.objects:
    base.objects.link(obj.copy())


def move_to(obj, collection):
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    collection.objects.link(obj)
    return obj

def material(name, color, roughness=.35, subsurface=0, coat=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = mat.diffuse_color
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Coat Weight'].default_value = coat
    shader.inputs['Coat Roughness'].default_value = .19
    shader.inputs['Subsurface Weight'].default_value = subsurface
    mat.roughness = roughness
    return mat

ivory = material('Ivory porcelain', (.89, .80, .65), .25, subsurface=.055, coat=.24)
cream = material('Cream porcelain', (.96, .89, .76), .35, subsurface=.05)
rose = material('Ear glaze • dusty rose', (.56, .24, .21), .37, subsurface=.045)
nose_glaze = material('Nose glaze • mauve', (.31, .105, .105), .32)
eye = material('Eyes • smoky quartz', (.021, .011, .012), .16, coat=.31)
rim = material('Eye rim • biscuit porcelain', (.69, .53, .387), .39)
line = material('Incised details', (.24, .12, .075), .36)
stage = material('Studio • warm slate', (.30, .29, .27), .57)
whisker = material('Whiskers • matte cream', (.87, .74, .58), .48)

def finish(obj, name, mat, collection=sculpt):
    obj.name = name
    move_to(obj, collection)
    obj.data.materials.append(mat)
    if obj.type == 'MESH':
        for face in obj.data.polygons:
            face.use_smooth = True
    return obj

def oval(name, position, scales, mat=ivory, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, location=position)
    obj = bpy.context.object
    obj.scale = scales
    obj.rotation_euler = rotation
    return finish(obj, name, mat)

def stroke(name, coords, radius, mat, collection=sculpt, tapered=False):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = 16
    curve.bevel_depth = radius
    curve.bevel_resolution = 3
    curve.use_fill_caps = True
    spline = curve.splines.new('BEZIER')
    spline.bezier_points.add(len(coords) - 1)
    for i, (point, co) in enumerate(zip(spline.bezier_points, coords)):
        point.co = co
        point.handle_left_type = point.handle_right_type = 'AUTO'
        if tapered:
            point.radius = (1 - .93 * i / (len(coords) - 1))
    obj = bpy.data.objects.new(name, curve)
    collection.objects.link(obj)
    curve.materials.append(mat)
    return obj

def mesh(name, vertices, faces, mat, collection=sculpt):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    data.materials.append(mat)
    for face in data.polygons:
        face.use_smooth = True
    return obj

# Blend the cheek, shoulders and crouched body into one continuous clay form.
masses = [
    oval('Pear-shaped torso', (0,.34,1.86), (.80,.94,.94), rotation=(-.19,0,0)),
    oval('Chest', (0,-.41,1.66), (.57,.66,.74), rotation=(.15,0,0)),
    oval('Neck', (0,-.39,2.22), (.6,.61,.71), rotation=(.34,0,0)),
    oval('Round forehead', (0,-.60,2.63), (.69,.64,.63), rotation=(-.22,0,0)),
    oval('Chin', (0,-.98,2.25), (.43,.43,.32)),
]
for side in [-1, 1]:
    masses += [
        oval('Haunch', (side*.48,.53,1.53), (.43,.61,.64), rotation=(-.23,side*.20,0)),
        oval('Tucked rear foot', (side*.54,.33,1.04), (.34,.57,.19), rotation=(0,0,side*.18)),
        oval('Front leg', (side*.33,-.62,1.36), (.225,.25,.47), rotation=(-.20,side*.12,0)),
        oval('Front paw', (side*.34,-.79,1.03), (.23,.33,.18), rotation=(0,0,side*.12)),
        oval('Rounded cheek', (side*.38,-.76,2.33), (.32,.45,.34)),
    ]
bpy.ops.object.select_all(action='DESELECT')
for obj in masses:
    obj.select_set(True)
bpy.context.view_layer.objects.active = masses[0]
bpy.ops.object.join()
rabbit = bpy.context.object
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
rabbit.name = 'Bunny • fused body, cheeks and paws'
rabbit.data.remesh_voxel_size = .026
bpy.ops.object.voxel_remesh()
polish = rabbit.modifiers.new('Soften sculpted joins', 'SMOOTH')
polish.factor = .95
polish.iterations = 12
bpy.ops.object.modifier_apply(modifier=polish.name)
rabbit.data.materials.clear()
rabbit.data.materials.append(ivory)
for face in rabbit.data.polygons:
    face.use_smooth = True

oval('Cotton tail', (-.27, 1.09, 1.55), (.35, .36, .36), cream, rotation=(.24, 0, 0))
oval('Tail curl', (-.31, 1.24, 1.68), (.24, .24, .23), cream)

# Each ear follows a curved axis and has an inset oval glaze on its front.
def ear(name, points, width, depth):
    p = [Vector(co) for co in points]
    def surface(t, a, offset=0):
        u = 1-t
        center = u**3*p[0] + 3*u*u*t*p[1] + 3*u*t*t*p[2] + t**3*p[3]
        tangent = (3*u*u*(p[1]-p[0]) + 6*u*t*(p[2]-p[1]) + 3*t*t*(p[3]-p[2])).normalized()
        lateral = Vector((tangent.z, 0, -tangent.x)).normalized()
        front = lateral.cross(tangent).normalized()
        taper = max(.015, sin(pi*t)**.62) * (1.12 - .28*t)
        return center + lateral*(width*taper*sin(a)) + front*(depth*taper*cos(a) + offset)
    rows, cols = 40, 48
    verts = [surface(i/rows, 2*pi*j/cols) for i in range(rows+1) for j in range(cols)]
    faces = [(i*cols+j, i*cols+(j+1)%cols, (i+1)*cols+(j+1)%cols, (i+1)*cols+j)
             for i in range(rows) for j in range(cols)]
    faces += [tuple(reversed(range(cols))), tuple(range(rows*cols, (rows+1)*cols))]
    mesh(name, verts, faces, ivory)
    glaze_vertices = [surface(.55, 0, .004)]
    glaze_faces = []
    for ring in range(1, 14):
        for j in range(cols):
            angle = 2*pi*j/cols
            t = .55 + .355 * ring/13 * cos(angle)
            a = .96 * ring/13 * sin(angle) * (.8 + .28*t)
            glaze_vertices.append(surface(t, a, .004))
    for j in range(cols):
        glaze_faces.append((0, 1+j, 1+(j+1)%cols))
    for i in range(12):
        for j in range(cols):
            a, b = 1+i*cols, 1+(i+1)*cols
            glaze_faces.append((a+j, b+j, b+(j+1)%cols, a+(j+1)%cols))
    mesh(name + ' • rose inset', glaze_vertices, [tuple(reversed(f)) for f in glaze_faces], rose)

ear('Near ear • angled outward', [(-.29,-.48,2.92), (-.65,-.44,3.47), (-.87,-.36,4.26), (-1.02,-.19,4.31)], .26, .14)
ear('Far ear • upright', [(.29,-.39,2.98), (.40,-.33,3.54), (.58,-.18,4.43), (.61,-.12,4.56)], .22, .125)

for side in [-1, 1]:
    yaw = side * 1.02
    oval('Sculpted eye surround', (side*.475, -.968, 2.662),
         (.231, .083, .249), rim, rotation=(.18, 0, yaw))
    oval('Polished eye', (side*.500, -.994, 2.67),
         (.185, .088, .207), eye, rotation=(.18, 0, yaw))
    oval('Cream muzzle', (side*.151,-1.285,2.272), (.229,.183,.169), cream, rotation=(0,side*.10,side*.14))
    for i in range(3):
        oval('Whisker follicle', (side*(.144+.055*i), -1.446+.021*i, 2.276+.028*(i%2)),
             (.013,.009,.013), rim)
        stroke('Fine whisker', [(side*.23,-1.43,2.28+.035*i),
                                (side*.47,-1.46,2.27+.072*i),
                                (side*(.68+.032*i),-1.40,2.23+.112*i)],
               .009, whisker, tapered=True)
    for offset in [-.057, .065]:
        x = side*.34+offset
        stroke('Incised toe', [(x,-1.085,1.067), (x,-1.065,1.105), (x,-1.025,1.13)],
               .009, rim, tapered=True)
# A softened heart shape gives the nose a rabbit's small inverted triangle.
nose = mesh('Heart-shaped nose', [
    (-.14,-1.42,2.417), (-.089,-1.453,2.463), (0,-1.46,2.448),
    (.089,-1.453,2.463), (.14,-1.42,2.417), (0,-1.477,2.331),
    (0,-1.54,2.421), (0,-1.343,2.405)
], [((i+1)%6, i, 6) for i in range(6)] + [(i,(i+1)%6,7) for i in range(6)], nose_glaze)
rounding = nose.modifiers.new('Rounded nose', 'SUBSURF')
rounding.levels = rounding.render_levels = 2
stroke('Mouth', [(0,-1.459,2.361),(0,-1.445,2.258),(0,-1.414,2.226)], .012, line, tapered=True)

# The queen's gown covers the top of her foot, so give the bunny a seat.
bpy.ops.mesh.primitive_cylinder_add(vertices=144, radius=1.19, depth=.05,
                                    location=(0, 0, 1.295))
seat = finish(bpy.context.object, 'Porcelain seat', ivory, base)
for face in seat.data.polygons:
    face.use_smooth = len(face.vertices) == 4
for obj in sculpt.objects:
    obj.location.z += .42


def point_at(obj, point):
    obj.rotation_euler = (Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()

bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-.012))
finish(bpy.context.object, 'Slate backdrop', stage, studio)
bpy.ops.object.camera_add(location=(-13.4, -12.8, 6.65))
camera = move_to(bpy.context.object, studio)
camera.name = 'Bunny portrait'
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 5.9
point_at(camera, (0,0,2.46))
scene.camera = camera

def softbox(name, pos, power, size, color):
    data = bpy.data.lights.new(name,'AREA')
    data.energy = power
    data.shape = 'DISK'
    data.size = size
    data.color = color
    light = bpy.data.objects.new(name,data)
    studio.objects.link(light)
    light.location = pos
    point_at(light, (0,0,2.1))

softbox('Key • warm softbox',(-4,-5,7),620,4.0,(1,.88,.75))
softbox('Fill • cool softbox',(4,-3,4),310,4.0,(.69,.84,1))
softbox('Rim • golden softbox',(-1,3,6),800,3.4,(1,.81,.58))
scene.world = bpy.data.worlds.new('Studio ambience')
scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.19,.25,.29,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value = .28
scene.render.engine = 'CYCLES'
scene.cycles.samples = 32 if DRAFT else 144
scene.cycles.adaptive_threshold = .015
scene.cycles.use_denoising = False
scene.render.resolution_x = 480 if DRAFT else 960
scene.render.resolution_y = 600 if DRAFT else 1200
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.filepath = '//docs/images/dragon-white-pawn.png'
bpy.ops.object.select_all(action='DESELECT')
rabbit.select_set(True)
bpy.context.view_layer.objects.active = rabbit
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.region_3d.view_camera_zoom = 5
            area.spaces.active.shading.color_type = 'MATERIAL'
            area.spaces.active.overlay.show_overlays = False
if DRAFT:
    scratch = ROOT.parent / 'scratch'
    scratch.mkdir(exist_ok=True)
    scene.render.filepath = str(scratch / 'dragon-pawn-draft.png')
else:
    bpy.context.preferences.filepaths.save_version = 0
    # Blender won't save over a file opened as an append library.
    with NamedTemporaryFile(dir=SET_FILE.parent, suffix='.blend', delete=False) as temp:
        staged_file = Path(temp.name)
    try:
        bpy.ops.wm.save_as_mainfile(filepath=str(staged_file), compress=True)
        staged_file.replace(SET_FILE)
    finally:
        staged_file.unlink(missing_ok=True)
bpy.ops.render.render(write_still=True)
