"""Build the Dragon and Magic white knight with Blender 4.3.

Run blender -b -P scripts/dragon_knight.py from the repository root.
Pass -- --draft for a smaller portrait without saving the set.
"""

import sys
from math import cos, pi, sin, tau
from pathlib import Path
from tempfile import NamedTemporaryFile

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parent.parent
SET_FILE = ROOT / "dragon-magic-chess.blend"
KNIGHT_SCENE = "White knight • Dragon and magic set"
KNIGHT_COLLECTION = "White knight • Snake elf enchantress"
QUEEN_SCENE = "White queen • Dragon and magic set"
DRAFT = "--" in sys.argv and "--draft" in sys.argv[sys.argv.index("--") + 1:]

sys.path.insert(0, str(ROOT / "scripts"))
from dragon_board import BOARD_SCENE, make_board, refresh_board_piece

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = KNIGHT_SCENE
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = .01
scene.unit_settings.length_unit = "MILLIMETERS"
with bpy.data.libraries.load(str(SET_FILE)) as (source, target):
    target.scenes = [name for name in source.scenes if name != KNIGHT_SCENE]
queen_scene = bpy.data.scenes[QUEEN_SCENE]
queen = queen_scene.collection.children["White queen • Elven sorceress"]


def collection(name, parent):
    group = bpy.data.collections.new(name)
    parent.children.link(group)
    return group


knight = bpy.data.collections.get(KNIGHT_COLLECTION)
if knight:
    # The appended board can already reference this collection. Keep its identity.
    bpy.data.batch_remove(ids=(*knight.children_recursive, *knight.all_objects))
    scene.collection.children.link(knight)
else:
    knight = collection(KNIGHT_COLLECTION, scene.collection)
base = collection("01 • Shared knight pedestal", knight)
costume = collection("02 • Porcelain costume", knight)
portrait = collection("03 • Elven portrait and pearl bob", knight)
pose = collection("04 • Bare arms and jewelry", knight)
serpent = collection("05 • Coiled serpent", knight)
studio = collection("Portrait studio", scene.collection)

for obj in queen.children["01 • Turned pedestal"].objects:
    base.objects.link(obj.copy())

skin = bpy.data.materials["Warm ivory portrait glaze"]
ivory = bpy.data.materials["Glazed ivory porcelain"]
pearl = bpy.data.materials["Pearl highlight"]
gold = bpy.data.materials["Polished antique gold"]
cobalt = bpy.data.materials["Cobalt enamel"]
hair = bpy.data.materials["Pearl hair glaze"]
sapphire = bpy.data.materials["Faceted sapphire"]
dark = bpy.data.materials["Midnight blue lining"]
biscuit = bpy.data.materials["Warm pearlescent ear recess"]


def mesh(name, vertices, faces, material, group, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    data.materials.append(material)
    for poly in data.polygons:
        poly.use_smooth = smooth
    return obj


def surface(name, fn, rows, columns, material, group, closed=False, caps=False, reverse=False):
    width = columns if closed else columns + 1
    vertices = [fn(i/rows, j/columns) for i in range(rows+1) for j in range(width)]
    faces = [(i*width+j, i*width+(j+1)%width, (i+1)*width+(j+1)%width, (i+1)*width+j)
             for i in range(rows) for j in range(columns)]
    if caps:
        faces += [tuple(reversed(range(width))), tuple(range(rows*width, (rows+1)*width))]
    if reverse:
        faces = [face[::-1] for face in faces]
    return mesh(name, vertices, faces, material, group)


def stroke(name, coords, radius, material, group, weights=None, loop=False):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 10
    data.bevel_depth = radius
    data.bevel_resolution = 3
    data.use_fill_caps = True
    spline = data.splines.new("BEZIER")
    spline.bezier_points.add(len(coords)-1)
    for index, (point, co) in enumerate(zip(spline.bezier_points, coords)):
        point.co = co
        point.handle_left_type = point.handle_right_type = "AUTO"
        if weights is not None:
            point.radius = weights[index]
    spline.use_cyclic_u = loop
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    data.materials.append(material)
    return obj


def oval(name, location, scale, material, group, axis=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=location)
    obj = bpy.context.object
    obj.name = name
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    group.objects.link(obj)
    obj.scale = scale
    if axis is not None:
        obj.rotation_euler = Vector(axis).to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(material)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def profile(keys, t):
    """Interpolate evenly spaced points on a sculpted profile."""
    i = min(int(t*(len(keys)-1)), len(keys)-2)
    u = t*(len(keys)-1)-i
    a, b, c, d = (Vector(keys[max(0, i-1)]), Vector(keys[i]),
                  Vector(keys[i+1]), Vector(keys[min(len(keys)-1, i+2)]))
    return b.lerp(c, 3*u*u-2*u**3) + .5*(c-a)*u*(1-u)**2 - .5*(d-b)*u*u*(1-u)


def ring_point(keys, t, angle, lift=0):
    x, y, z, rx, ry = profile(keys, t)
    return x+(rx+lift)*sin(angle), y-(ry+lift)*cos(angle), z


def loft(name, keys, material, group):
    return surface(name, lambda u,v: ring_point(keys, u, tau*v), 72, 64,
                   material, group, closed=True, caps=True)


bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=1.181, depth=.055, location=(0,0,1.311))
seat = bpy.context.object
seat.name = "Porcelain seat"
scene.collection.objects.unlink(seat)
base.objects.link(seat)
seat.data.materials.append(ivory)
for poly in seat.data.polygons:
    poly.use_smooth = len(poly.vertices) == 4

# One foot leads, with the hips and shoulders turned gently toward the serpent.
body_forms = []
for foot, knee, hip, turn in [
    ((-.48,-.26), (-.47,-.19), (-.29,.00), (-.09,-.26,.04)),
    ((.40,.28), (.35,.19), (.28,.08), (.13,-.25,.04)),
]:
    x, y = foot
    body_forms.append(oval("Pointed porcelain boot", (x+.04,y-.14,1.465),
                           (.153,.112,.31), ivory, costume, turn))
    leg = [(x,y,1.42,.125,.14), (x,y,1.65,.114,.119),
           (x*.99,y+.03,1.94,.146,.139), (*knee,2.30,.163,.152),
           (*knee,2.57,.153,.163), (*hip,2.96,.205,.207),
           (hip[0]*.89,hip[1]+.018,3.21,.229,.219),
           (hip[0]*.62,hip[1]+.034,3.51,.124,.133)]
    body_forms.append(loft("Porcelain leg and tall boot", leg, ivory, costume))
    for t in (.494,.527):
        stroke("Inlaid boot rim", [ring_point(leg,t,tau*i/48,.005) for i in range(48)],
               .013, gold, costume, loop=True)
    stroke("Boot seam", [ring_point(leg,t,.04,.002) for t in (.102,.196,.298,.391,.476)],
           .014, pearl, costume, (.18,.8,1,.78,.12))

bodice = [
    (0,.08,3.08,.315,.192), (0,.073,3.22,.435,.264), (-.008,.059,3.40,.472,.283),
    (-.044,.04,3.60,.346,.238), (-.051,.021,3.81,.319,.219),
    (-.060,-.003,4.03,.397,.29), (-.072,-.024,4.26,.477,.315),
    (-.082,-.026,4.48,.499,.264), (-.09,-.015,4.63,.371,.207),
    (-.096,.003,4.76,.194,.156),
]
body_forms.append(loft("Fitted ivory cuirass", bodice, ivory, costume))
bpy.ops.object.select_all(action="DESELECT")
for form in body_forms:
    form.select_set(True)
bpy.context.view_layer.objects.active = body_forms[-1]
bpy.ops.object.join()
figure = bpy.context.object
figure.name = "Continuous porcelain cuirass, legs and boots"
figure.data.remesh_voxel_size = .012
bpy.ops.object.voxel_remesh()
polish = figure.modifiers.new("Polished ceramic joins", "SMOOTH")
polish.factor = .8
polish.iterations = 5
bpy.ops.object.modifier_apply(modifier=polish.name)
figure.data.materials.clear()
figure.data.materials.append(ivory)
for poly in figure.data.polygons:
    poly.use_smooth = True


def enamel_point(u, v):
    t = .24+.63*u
    half = .32+.17*sin(pi*u)
    return ring_point(bodice, t, (2*v-1)*half-.055, .009)


surface("Cobalt bodice inset", enamel_point, 48, 24, cobalt, costume)
for edge in (0,1):
    stroke("Gilt bodice piping", [enamel_point(i/36,edge) for i in range(37)],
           .015, gold, costume)
stroke("Gilt neckline", [ring_point(bodice,.872+.047*abs(sin(a)),a,.007)
       for a in [-1.75+i*3.5/40 for i in range(41)]], .025, gold, costume)
stroke("Woven gold waist cinch", [ring_point(bodice,.394-.067*max(0,cos(a))**5,a,.013)
       for a in [tau*i/64 for i in range(64)]], .032, gold, costume, loop=True)


def mantle_point(u, v):
    theta = 1.03 + 4.22*v + .22*u*sin(tau*v)
    pleat = (.028*sin(26*v+1.9*u)+.018*cos(53*v-2*u))*u
    rx = .412 + .44*sin(1.15*pi*u/2) + pleat
    ry = .275+.24*u+pleat
    return (.031*u+rx*sin(theta), .06+.13*u-ry*cos(theta),
            3.57-(1.30+.16*cos(tau*v)-.13*sin(tau*v))*u)


drape = surface("Split hip mantle • folded porcelain", mantle_point, 48, 112, ivory, costume, reverse=True)
drape.data.materials.append(cobalt)
shell = drape.modifiers.new("Cobalt glazed lining", "SOLIDIFY")
shell.thickness = .044
shell.material_offset = shell.material_offset_rim = 1
for edge in (0,1):
    stroke("Mantle front braid", [mantle_point(i/30,edge) for i in range(31)], .022, gold, costume)
for line in (.94, .986):
    stroke("Paired gilt mantle hems", [mantle_point(line,i/64) for i in range(65)],
           .014, gold, costume)
for sign in (-1,1):
    x = .103*sign-.06
    stroke("Gilt chest flourish", [(x,-.325,4.11),(x+.05*sign,-.351,4.25),
           (x-.034*sign,-.352,4.33),(x-.05*sign,-.346,4.25)], .015, gold, costume,
           (.27,.91,1,.19))
oval("Sapphire bodice clasp", (-.087,-.356,4.31), (.059,.033,.087), sapphire, costume)

# Reuse the set's sculpted facial forms under a new haircut and jewelry.
head_pose = (Matrix.Translation((-.11,-.024,5.50)) @ Matrix.Rotation(.13,4,"Z")
             @ Matrix.Diagonal((.93,.87,.88,1)) @ Matrix.Translation((0,0,-6.73)))
face_collection = queen.children["04 • Sculpted porcelain portrait"]
for source in face_collection.objects:
    obj = source.copy()
    portrait.objects.link(obj)
    obj.matrix_world = head_pose @ source.matrix_basis


def head_point(x, y, z):
    return head_pose @ Vector((x,y,z))


def bob(u,v,lift=0):
    theta = (v-.5)*tau
    front = max(0,cos(theta))
    hem = 2.09-.96*front**3+.034*cos(24*theta)+.032*sin(theta)*front
    phi = .008+u*(hem-.008)
    ripple = (.012*cos(44*theta+.8*u)+.008*sin(23*theta))*sin(phi)
    return head_point((.526+ripple+lift)*sin(phi)*sin(theta),
                      .063-(.488+ripple+lift)*sin(phi)*cos(theta),
                      6.74+(.604+lift)*cos(phi)-.31*u**3*(1-front**4))


bob_shell = surface("Pearl bob with scalloped bangs", bob, 64, 160, hair, portrait, closed=True, reverse=True)
bob_shell.modifiers.new("Porcelain hair thickness", "SOLIDIFY").thickness = .024
for i in range(78):
    v = (i+.31)/78
    stroke("Combed pearl ridge", [bob(u,v+.003*sin(pi*u),.004)
           for u in (.09,.23,.41,.60,.79,.91,.984)], .009, pearl, portrait,
           (.12,.42,.79,.9,.93,.73,.04))
for side in (-1,1):
    spiral = [(side*.57,-.092,6.76),(side*.667,-.153,6.607),
              (side*.57,-.171,6.49),(side*.48,-.18,6.385),
              (side*.57,-.185,6.306),(side*.661,-.16,6.364),
              (side*.604,-.165,6.407)]
    stroke("Spiral ear pendant", [head_point(*co) for co in spiral], .033, gold, portrait,
           (.52,.93,1,.94,.85,.74,.10))
    oval("Sapphire ear stud", head_point(*spiral[0]), (.044,.033,.045), sapphire, portrait)

for z in (4.83,4.91):
    stroke("Gilt choker rim", [(-.102+.186*sin(a),.040-.158*cos(a),z)
           for a in [tau*i/48 for i in range(48)]], .019, gold, pose, loop=True)
stroke("Cobalt choker ribbon", [(-.102+.184*sin(a),.040-.156*cos(a),4.872)
       for a in [tau*i/48 for i in range(48)]], .037, cobalt, pose, loop=True)
oval("Choker cabochon", (-.106,-.157,4.836), (.052,.026,.071), sapphire, pose)

# The serpent clings to a raised forearm. The opposite arm hangs open.
elbow = Vector((.91,-.012,3.78))
wrist = Vector((1.13,-.47,4.74))
for label, coords, radii in [
    ("Raised", [( .316,.00,4.47),(.54,-.012,4.43),(.73,.031,4.10),elbow,
                elbow.lerp(wrist,.32),elbow.lerp(wrist,.67),wrist],
     (1.22,1.25,.92,.77,.83,.67,.52)),
    ("Lowered", [(-.415,.015,4.49),(-.607,.012,4.38),(-.773,.052,4.08),
                 (-.902,.057,3.80),(-.965,-.015,3.54),(-1.012,-.094,3.28)],
     (1.23,1.18,.96,.77,.69,.51)),
]:
    stroke(label + " bare arm", coords, .173, skin, pose, radii)

for origin, direction, label in [
    (wrist,(.19,-.32,.93),"Raised"),
    (Vector((-1.012,-.094,3.28)),(-.16,-.20,-.97),"Lowered"),
]:
    along = Vector(direction).normalized()
    across = along.cross(Vector((0,-1,0))).normalized()
    front = across.cross(along)
    palm = origin+.097*along
    oval(label+" palm", palm, (.103,.065,.154), skin, pose, along)
    for i in range(4):
        finger = palm+(.072-.043*i)*across+.067*along
        length = (.161,.186,.169,.131)[i]
        stroke(label+" finger", [finger, finger+.50*length*along,
               finger+.86*length*along+.022*front,
               finger+length*along+.062*front-.011*across], .029, skin, pose,
               (1,.90,.81,.53))
    thumb = palm+.068*across-.035*along
    stroke(label+" thumb", [thumb,thumb+.075*across+.062*along,
           thumb+.067*across+.12*along+.044*front], .041, skin, pose, (1,.82,.46))

# Wind the serpent around the actual forearm axis, then lift the head beside the palm.
axis = (wrist-elbow).normalized()
across = axis.cross(Vector((0,-1,0))).normalized()
front = across.cross(axis)
coil = []
radii = []
for i in range(61):
    t = i/60
    angle = .38 - 2.55*tau*(1-t)
    radius = .203-.042*t
    coil.append(elbow.lerp(wrist,.05+.88*t)+radius*(cos(angle)*across+sin(angle)*front))
    radii.append(min(1,.095+5*t)*(.066+.035*t))
coil.extend([Vector(co) for co in [
    (1.31,-.54,4.72), (1.43,-.61,4.85), (1.51,-.648,5.02),
    (1.53,-.69,5.17), (1.50,-.75,5.27), (1.431,-.849,5.30),
    (1.34,-.943,5.273), (1.290,-.986,5.25),
]])
radii.extend([.102,.105,.104,.103,.117,.135,.112,.068])
spine = [(*center,r) for center,r in zip(coil,radii)]


def snake_frame(t):
    *position, radius = profile(spine,t)
    tangent = Vector(profile(spine,min(1,t+.0005))[:3])-Vector(profile(spine,max(0,t-.0005))[:3])
    tangent.normalize()
    reference = Vector((0,0,1)) if t>.925 else (Vector(position)-elbow)
    # The outward frame on the coils blends into the crown of the head.
    if t <= .925:
        reference -= axis*reference.dot(axis)
        reference = reference.normalized().lerp(Vector((0,0,1)), max(0,(t-.87)/.055))
    dorsal = (reference-tangent*reference.dot(tangent)).normalized()
    lateral = dorsal.cross(tangent).normalized()
    return Vector(position), dorsal, lateral, radius


def snake_point(t, v, lift=0):
    center, dorsal, lateral, radius = snake_frame(t)
    flat = 1-.37*max(0,min(1,(t-.935)/.050))
    return center+(radius*flat+lift)*cos(tau*v)*dorsal+(radius+lift)*sin(tau*v)*lateral


body = surface("Continuous coiled serpent with tapered tail and sculpted snout",
               snake_point, 400, 48, cobalt, serpent, closed=True, caps=True, reverse=True)
body.data.materials.append(pearl)
for face in body.data.polygons[:-2]:
    if 17 <= face.index % 48 <= 30:
        face.material_index = 1

# Shallow raised scale chevrons sit on the dark dorsal glaze.
for i in range(2,62):
    t = i*.0148
    for j in range(-2,3):
        v = (.064*j+.027*(i%2)) % 1
        stroke("Carved dorsal scale", [snake_point(t-.0033,v-.024,.002),
               snake_point(t+.0041,v,.0035),snake_point(t-.0033,v+.024,.002)],
               .0052, gold if j == 0 and i%3 == 0 else sapphire, serpent, (.16,1,.16))

for side in (-1,1):
    eye = snake_point(.954,side*.17,.010)
    oval("Serpent gold eye", eye, (.027,.025,.027), gold, serpent)
    oval("Serpent slit pupil", eye+Vector((side*.012,-.019,.006)), (.008,.009,.017), dark, serpent)
    stroke("Serpent mouth seam", [snake_point(t,side*.318,.002) for t in (.949,.965,.982,.995,1)],
           .007, dark, serpent, (.15,.72,1,.66,.24))
    oval("Serpent nostril", snake_point(.984,side*.122,.003), (.011,.009,.009), dark, serpent)
stroke("Gilt spear on the serpent crown", [snake_point(t,v,.003) for t,v in
       ((.93,0),(.946,-.062),(.971,0),(.946,.062),(.93,0))], .009, gold, serpent,
       (.13,.80,1,.80,.13))

for source in queen_scene.camera.users_collection[0].objects:
    if source.type != "CAMERA":
        studio.objects.link(source.copy())
scene.world = queen_scene.world


def camera(name, location, target, scale):
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = scale
    obj = bpy.data.objects.new(name, data)
    studio.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
    return obj


scene.camera = camera("White knight portrait", (3.8,-18,5.85), (.03,0,3.04), 6.85)
camera("Serpent close-up", (8,-15,7.15), (.53,-.19,4.92), 3.0)
scene.render.engine = "CYCLES"
scene.cycles.samples = 20 if DRAFT else 128
scene.cycles.adaptive_threshold = .022
scene.cycles.use_denoising = False
scene.view_settings.view_transform = "AgX"
scene.render.resolution_x = 480 if DRAFT else 960
scene.render.resolution_y = 600 if DRAFT else 1200
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = "//docs/images/dragon-white-knight.png"
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = None
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.overlay.show_overlays = False
            view.shading.color_type = "MATERIAL"
            view.region_3d.view_perspective = "CAMERA"
            view.region_3d.view_camera_zoom = 3

if DRAFT:
    scratch = ROOT.parent / "scratch"
    scratch.mkdir(exist_ok=True)
    scene.render.filepath = str(scratch / "dragon-knight-draft.png")
else:
    board = bpy.data.scenes.get(BOARD_SCENE)
    if board and any(obj.get("portrait_scene") == KNIGHT_SCENE for obj in board.objects):
        refresh_board_piece(scene, knight)
    else:
        make_board()
        bpy.context.window.scene = scene
    bpy.context.preferences.filepaths.save_version = 0
    # Save beside the source before replacing the file open as an append library.
    with NamedTemporaryFile(dir=SET_FILE.parent, suffix=".blend", delete=False) as temp:
        staged_file = Path(temp.name)
    try:
        bpy.ops.wm.save_as_mainfile(filepath=str(staged_file), compress=True)
        staged_file.replace(SET_FILE)
    finally:
        staged_file.unlink(missing_ok=True)
bpy.ops.render.render(write_still=True)
