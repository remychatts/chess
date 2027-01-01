"""Build the Dragon and Magic white king with Blender 4.3.

From the repository root:
    blender -b -P scripts/dragon_king.py
Pass -- --draft to render a smaller preview without saving the set.
"""

import sys
from math import cos, exp, pi, sin, sqrt, tau
from pathlib import Path
from tempfile import NamedTemporaryFile

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
SET_FILE = ROOT / "dragon-magic-chess.blend"
KING_SCENE = "White king • Dragon and magic set"
KING_COLLECTION = "White king • Poseidon"
DRAFT = "--" in sys.argv and "--draft" in sys.argv[sys.argv.index("--") + 1:]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = KING_SCENE
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = .01
scene.unit_settings.length_unit = "MILLIMETERS"

with bpy.data.libraries.load(str(SET_FILE)) as (source, target):
    target.scenes = [name for name in source.scenes if name != KING_SCENE]
queen_scene = bpy.data.scenes["White queen • Dragon and magic set"]
queen = queen_scene.collection.children["White queen • Elven sorceress"]


def collection(name, parent):
    group = bpy.data.collections.new(name)
    parent.children.link(group)
    return group


# The appended board may still instance the previous portrait.
previous_king = bpy.data.collections.get(KING_COLLECTION)
if previous_king:
    previous_king.name = "Previous Poseidon portrait"
king = collection(KING_COLLECTION, scene.collection)
base = collection("01 • Turned pedestal", king)
for obj in queen.children["01 • Turned pedestal"].objects:
    base.objects.link(obj.copy())

robes = collection("02 • Porcelain robes and enamel mantle", king)
face = collection("03 • Sculpted porcelain portrait", king)
hair = collection("04 • Swept pearl hair and beard", king)
regalia = collection("05 • Crown, clasp and trident", king)
studio = collection("Portrait studio", scene.collection)

ivory = bpy.data.materials["Glazed ivory porcelain"]
skin = bpy.data.materials["Warm ivory portrait glaze"]
pearl = bpy.data.materials["Pearl highlight"]
silver = bpy.data.materials["Pearl hair glaze"]
shade = bpy.data.materials["Champagne brows"]
crease = bpy.data.materials["Warm face accents"]
gold = bpy.data.materials["Polished antique gold"]
cobalt = bpy.data.materials["Cobalt enamel"]
lining = bpy.data.materials["Midnight blue lining"]
sapphire = bpy.data.materials["Faceted sapphire"]


def surface(name, point, rows, columns, mat, group, closed=True, caps=False):
    width = columns if closed else columns + 1
    vertices = [point(i / rows, j / columns)
                for i in range(rows + 1) for j in range(width)]
    faces = []
    for i in range(rows):
        for j in range(columns):
            a = i * width + j
            b = i * width + (j + 1) % width
            faces.append((a, b, b + width, a + width))
    if caps:
        faces.extend([tuple(reversed(range(width))), tuple(range(rows * width, len(vertices)))])
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    data.materials.append(mat)
    for poly in data.polygons:
        poly.use_smooth = True
    return obj


def stroke(name, points, radius, mat, group, taper=None, loop=False):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 10
    data.bevel_depth = radius
    data.bevel_resolution = 4
    data.use_fill_caps = True
    spline = data.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for i, (point, co) in enumerate(zip(spline.bezier_points, points)):
        point.co = co
        point.handle_left_type = point.handle_right_type = "AUTO"
        if taper:
            point.radius = taper[i]
    spline.use_cyclic_u = loop
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    data.materials.append(mat)
    return obj


def oval(name, location, scale, mat, group, tilt=0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.users_collection[0].objects.unlink(obj)
    group.objects.link(obj)
    obj.scale = scale
    obj.rotation_euler.y = tilt
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def profile(keys, position):
    """Interpolate profile rows with cubic tangents."""
    i = next((i for i in range(len(keys) - 1) if position <= keys[i + 1][0]), len(keys) - 2)
    a, b = keys[i:i + 2]
    before = keys[max(0, i - 1)]
    after = keys[min(len(keys) - 1, i + 2)]
    span = b[0] - a[0]
    t = (position - a[0]) / span
    return tuple((2*t**3 - 3*t*t + 1)*a[j] + (-2*t**3 + 3*t*t)*b[j]
                 + (t**3 - 2*t*t + t)*span*(b[j] - before[j])/(b[0] - before[0])
                 + (t**3 - t*t)*span*(after[j] - a[j])/(after[0] - a[0])
                 for j in range(1, len(a)))


def sweep(name, keys, mat, group, grooves=0, highlights=()):
    """Sweep an oval section along a sculpted lock, sleeve or fitting."""
    def point(u, v):
        x, y, z, width, depth = profile(keys, u)
        start = Vector(profile(keys, max(0, u-.001))[:3])
        end = Vector(profile(keys, min(1, u+.001))[:3])
        tangent = (end - start).normalized()
        across = Vector((0, -1, 0)).cross(tangent).normalized()
        front = tangent.cross(across)
        angle = tau * v
        ripple = 1 + grooves*cos(8*angle + 1.4*sin(pi*u))
        return Vector((x, y, z)) + ripple*(across*width*cos(angle) + front*depth*sin(angle))

    surface(name, point, 46, 32, mat, group, caps=True)
    for angle in highlights:
        stroke("Fine carved pearl ridge", [point(.05 + .89*i/22, angle) for i in range(23)],
               .007, pearl, group, [.64*sin(pi*i/22)**.55+.12 for i in range(23)])


tunic = [
    (1.29, 1.12, .92, .065), (1.53, 1.12, .87, .07), (2.21, .94, .74, .09),
    (3.16, .74, .57, .075), (4.06, .63, .44, .04), (4.70, .66, .43, .02),
    (5.26, .83, .47, .06), (5.63, .90, .45, .075), (5.89, .71, .38, .07),
    (6.07, .30, .24, .055),
]


def robe_point(u, v, lift=0):
    z = 1.29 + 4.78*u
    rx, ry, center = profile(tunic, z)
    theta = tau*v
    fold = (.030*cos(10*theta+3*u) + .017*sin(15*theta-5*u)) * (1-.65*u)
    return (rx+lift+fold)*sin(theta), center-(ry+lift+fold)*cos(theta), z


surface("Fluted ivory chiton", robe_point, 92, 132, ivory, robes, caps=True)
for u, radius in ((.038,.018), (.060,.011), (.61,.023), (.648,.014)):
    stroke("Gilt chiton band", [robe_point(u, i/80, .011) for i in range(80)],
           radius, gold, robes, loop=True)

# The gold embroidery curls like breaking waves around the hem.
for repeat in range(18):
    stroke("Wave embroidery", [robe_point(.088+z, (repeat+x)/18, .014)
                               for x, z in ((-.37,0),(-.17,.014),(.07,.024),
                                            (.25,.015),(.17,.007),(.02,.011))],
           .012, gold, robes, (.28,.78,1,.78,.62,.15))


def mantle(u, v):
    z = 1.51+4.53*u
    rx, ry, center, opening = profile([
        (0,1.48,1.04,.14,.82), (.19,1.25,.91,.14,.83), (.40,1.02,.77,.14,.77),
        (.63,.82,.63,.11,.65), (.80,.89,.59,.06,.35), (.91,.97,.49,.07,.24),
        (.965,.69,.40,.08,.27), (1,.32,.27,.065,.53),
    ], u)
    theta = opening + v*(tau-2*opening)
    ripple = (.052*cos(13*theta+3*u)+.023*sin(17*theta-2*u))*(1-.7*u)
    z += (1-u)**3*(.10*cos(5*theta) + .13*sin(theta))
    return (rx+ripple)*sin(theta)-.13*(1-u)**2, center-(ry+ripple)*cos(theta), z


cloak = surface("Cobalt shoulder mantle", mantle, 86, 130, cobalt, robes, closed=False)
cloak.data.materials.append(lining)
thickness = cloak.modifiers.new("Enamel thickness", "SOLIDIFY")
thickness.thickness = .047
thickness.material_offset = thickness.material_offset_rim = 1
for v in (0, .013, .987, 1):
    stroke("Mantle gilt piping", [mantle(i/46, v) for i in range(47)],
           .022 if v in (0,1) else .011, gold, robes)
stroke("Mantle gilt hem", [mantle(0, i/64) for i in range(65)], .025, gold, robes)

sweep("Trident arm • carved sleeve", [
    (0,-.67,.005,5.67,.21,.25),(.22,-.92,-.12,5.41,.265,.26),
    (.5,-1.10,-.30,5.04,.23,.23),(.72,-1.27,-.46,4.99,.21,.22),
    (1,-1.65,-.61,5.21,.146,.157),
], ivory, robes, .045)
sweep("Resting arm • carved sleeve", [
    (0,.68,.039,5.67,.20,.24),(.25,.96,-.05,5.36,.26,.24),
    (.51,1.05,-.16,4.91,.215,.21),(.72,.98,-.39,4.64,.19,.18),
    (1,.70,-.57,4.63,.134,.143),
], ivory, robes, .06)
for x,y,z in ((-1.60,-.61,5.19),(.72,-.57,4.63)):
    oval("Enamel cuff", (x,y,z), (.171,.175,.147), cobalt, regalia)
    oval("Gilt cuff lip", (x+(-.082 if x<0 else -.065),y-.009,z+.012),
         (.106,.170,.136), gold, regalia)
oval("Hand curled around the shaft", (-1.78,-.64,5.24), (.184,.16,.17), skin, robes)
oval("Hand resting on the robe", (.56,-.565,4.60), (.183,.132,.132), skin, robes, -.32)
for i in range(4):
    oval("Curled fingers", (-1.80,-.761,5.145+i*.061), (.129,.062,.034), skin, robes, -.10)
    stroke("Resting fingers", [(.60,-.661,4.63-i*.044),(.49,-.677,4.63-i*.044),
                               (.389,-.636,4.60-i*.044)], .034, skin, robes, (.93,1,.45))
oval("Thumb over grip", (-1.705,-.786,5.31), (.066,.061,.110), skin, robes, -.49)

oval("Sapphire mantle clasp setting", (.49,-.424,5.67), (.116,.049,.136), gold, regalia, .30)
oval("Sapphire mantle clasp", (.49,-.466,5.67), (.073,.044,.09), sapphire, regalia, .30)
oval("Porcelain neck", (0,.069,6.08), (.278,.243,.42), skin, face)

head = [
    (6.08,.028,.058,.041), (6.21,.261,.24,.02), (6.38,.410,.321,.026),
    (6.60,.466,.365,.050), (6.83,.495,.415,.066), (7.03,.489,.432,.081),
    (7.22,.466,.421,.091), (7.42,.395,.359,.103), (7.59,.250,.245,.115),
    (7.66,.006,.009,.115),
]


def facial_relief(x,z):
    def bump(cx, cz, wx, wz):
        distance = abs(x) if cx else x
        return exp(-((distance-cx)/wx)**2-((z-cz)/wz)**2)
    return (.108*bump(0,6.97,.082,.172) + .126*bump(0,6.778,.105,.074)
            + .044*bump(.114,6.743,.057,.040)
            + .064*bump(.279,6.877,.135,.109)
            + .080*bump(.217,7.141,.173,.064)
            - .055*bump(.229,7.032,.13,.077)
            + .038*bump(0,6.62,.162,.071))


def head_point(z, theta):
    rx, ry, center = profile(head, z)
    x = rx*sin(theta)
    front = cos(theta)
    return x, center-ry*front-facial_relief(x,z)*max(front,0)**3, z


def face_point(x,z,lift=0):
    rx, ry, center = profile(head, z)
    front = sqrt(max(0, 1-(x/rx)**2))
    return x, center-ry*front-facial_relief(x,z)*front**3-lift, z


surface("Head • heavy brow, nose and cheekbones",
        lambda u,v: head_point(6.08+1.58*u, tau*v), 110, 160, skin, face, caps=True)

for side in (-1,1):
    oval("Rounded ear", (side*.464,.048,6.92), (.103,.099,.175), skin, face, side*-.13)
    oval("Ear recess", (side*.517,-.014,6.929), (.043,.040,.102),
         bpy.data.materials["Warm pearlescent ear recess"], face)

    def eye(q, r, lift=0):
        span = max(0, 1-q*q)**.68
        x = side*(.232+.141*q)
        z = 7.026+.020*q+r*span*(.050 if r > 0 else .043)
        return face_point(x,z,.010+.021*span*(1-r*r)+lift)

    surface("Porcelain eye", lambda u,v: eye(-.999+1.998*u, 2*v-1), 40, 14,
            bpy.data.materials["Eye porcelain"], face, closed=False)
    for edge in (-1,1):
        stroke("Heavy upper lid" if edge==1 else "Lower lid",
               [eye((i-15)/15,edge,.004) for i in range(31)],
               .016 if edge==1 else .012, skin, face,
               [.29+.71*sin(pi*i/30)**.6 for i in range(31)])
    for name, radius, finish, lift in (
        ("Sapphire iris ring",.054,lining,.003), ("Sapphire iris",.043,sapphire,.006),
        ("Pupil",.020,bpy.data.materials["Black violet pupil"],.009),
    ):
        def iris(u,v):
            angle = tau*v
            q = -.07+u*radius*cos(angle)/.141
            r = u*radius*sin(angle)/.055
            return eye(q,r,lift)
        surface(name, iris, 10, 48, finish, face)
    oval("Eye catchlight", eye(-.18,.29,.011), (.010,.005,.010), pearl, face)
    stroke("Carved pearl eyebrow",
           [face_point(side*x,z,.012) for x,z in ((.091,7.132),(.166,7.163),(.252,7.163),
                                                  (.333,7.137),(.391,7.110))],
           .033, silver, hair, (.45,.92,1,.72,.12))
    stroke("Eyebrow shadow",
           [face_point(side*x,z,.005) for x,z in ((.10,7.114),(.174,7.136),(.253,7.136),
                                                 (.335,7.115),(.377,7.095))],
           .011, shade, face, (.20,.72,.79,.58,.09))
    stroke("Nostril", [face_point(side*x,z,.006) for x,z in ((.067,6.753),(.104,6.749),(.132,6.756))],
           .012, crease, face, (.42,.96,.26))
    stroke("Under-eye crease",
           [face_point(side*x,z,.003) for x,z in ((.157,6.961),(.226,6.948),(.302,6.951),(.363,6.983))],
           .008, shade, face, (.07,.60,.46,.08))

for j in range(2):
    stroke("Carved forehead line", [face_point(x,7.255+j*.072+.018*cos(x*8),.002)
                                   for x in (-.28,-.18,-.08,.04,.16,.265)],
           .008, shade, face, (.12,.43,.57,.60,.48,.10))
stroke("Mouth under moustache", [face_point(x,6.591+.014*cos(12*x),.015)
                                 for x in (-.191,-.102,0,.09,.187)],
       .017, crease, face, (.23,.68,1,.67,.23))

# The crown leaves the forehead and the swept hairline visible.
oval("Pearl coiffure core", (.011,.182,7.264), (.497,.389,.478), silver, hair)
for i in range(9):
    x = -.39+i*.093
    height = .17*(1-(x/.49)**2)
    sweep("Swept-back ridge", [
        (0,x,-.227+abs(x)*.32,7.38+height,.047,.046),
        (.23,x+.077,-.222+abs(x)*.16,7.55+height*.67,.084,.076),
        (.48,x+.104,-.006,7.68+height*.62,.095,.081),
        (.74,x+.058,.277,7.63+height*.36,.090,.072),
        (1,x*.63,.488,7.40,.025,.023),
    ], silver, hair, .08, (.14,.23,.31))
for side in (-1,1):
    for i in range(3):
        sweep("Sculpted temple wave", [
            (0,side*(.325+i*.039),-.256+i*.056,7.49-i*.038,.048,.048),
            (.33,side*(.462+i*.022),-.055+i*.063,7.40-i*.090,.073,.059),
            (.71,side*(.493-i*.014),.16+i*.074,7.22-i*.096,.074,.053),
            (1,side*(.39-i*.024),.341+i*.045,6.94-i*.075,.018,.017),
        ], silver, hair, .08, (.17,.28))
    sweep("Sideburn meeting the beard", [
        (0,side*.442,-.061,7.150,.074,.055),(.33,side*.460,-.10,6.919,.066,.063),
        (.65,side*.422,-.19,6.64,.082,.078),(1,side*.327,-.285,6.35,.056,.056),
    ], silver, hair, .07, (.16,.28))
    sweep("Swept moustache", [
        (0,side*.025,-.419,6.681,.037,.046),(.27,side*.145,-.424,6.66,.060,.063),
        (.58,side*.259,-.377,6.593,.075,.064),(.83,side*.347,-.302,6.494,.053,.054),
        (1,side*.366,-.278,6.376,.010,.011),
    ], pearl, hair, .068, (.14,.26))

sweep("Full beard under the carved locks", [
    (0,0,-.26,6.61,.302,.085),(.24,0,-.356,6.425,.436,.164),
    (.47,.023,-.396,6.15,.431,.224),(.72,.045,-.461,5.76,.359,.205),
    (.88,.051,-.481,5.52,.226,.150),(1,.019,-.492,5.35,.041,.039),
], silver, hair, .09)

for i in range(9):
    x = (i-4)*.090
    wave = sin(i*1.78)
    edge = abs(i-4)/4
    sweep("Flowing beard lock", [
        (0,x,-.405+.154*edge,6.58+.046*edge,.029,.032),
        (.21,x*1.12,-.502+.138*edge,6.395,.089,.068),
        (.43,x*1.10+.061*wave,-.580+.117*edge,6.155,.085,.079),
        (.67,x*.94-.045*wave,-.639+.119*edge,5.852+.082*edge,.085,.075),
        (.86,x*.71+.047*wave,-.635+.116*edge,5.594+.155*edge,.066,.067),
        (1,x*.47+.062*wave,-.558+.099*edge,5.300+.235*edge,.009,.015),
    ], pearl if i in (2,5,7) else silver, hair, .105, (.14,.215,.30,.37))

# An open coronet echoes the flared silhouette of the trident.
for z in (7.41,7.483):
    stroke("Gold coronet rail", [(.507*sin(tau*i/64),.115-.446*cos(tau*i/64),
                                 z+.067*cos(tau*i/64)) for i in range(64)],
           .024, gold, regalia, loop=True)
for i in range(8):
    theta = tau*i/8
    height = (.33 if i==0 else .23) + .042*cos(theta)
    for side in (-1,1):
        def crown_point(turn, radius, rise):
            angle = theta + side*turn
            return radius*sin(angle), .115-.88*radius*cos(angle), 7.467+.067*cos(theta)+rise
        stroke("Coronet scallop", [crown_point(a,r,z) for a,r,z in
                                  ((.27,.505,0),(.131,.521,height*.33),(.082,.523,height*.69),
                                   (0,.532,height))],
               .024, gold, regalia, (.73,1,.84,.34))
    oval("Coronet finial", crown_point(0,.536,height), (.032,.032,.039), gold, regalia)
oval("Crown sapphire bezel", (0,-.362,7.669), (.093,.051,.113), gold, regalia)
oval("Crown sapphire", (0,-.404,7.669), (.058,.044,.075), sapphire, regalia)

shaft_x, shaft_y = -1.81, -.670
stroke("Ivory trident haft", [(shaft_x,shaft_y,1.37),(shaft_x,shaft_y,7.30)],
       .067, ivory, regalia)
for z in (1.42,1.55,4.91,5.52,6.94,7.12):
    oval("Gold trident ferrule", (shaft_x,shaft_y,z), (.088,.088,.072), gold, regalia)
oval("Sapphire below the tines", (shaft_x,shaft_y-.045,7.203), (.099,.072,.124), sapphire, regalia)
for side in (-1,1):
    sweep("Flared outer trident tine", [
        (0,shaft_x,shaft_y,7.22,.090,.068),(.22,shaft_x+side*.214,shaft_y,7.32,.085,.065),
        (.45,shaft_x+side*.384,shaft_y,7.51,.064,.055),
        (.72,shaft_x+side*.433,shaft_y,7.79,.047,.044),
        (.88,shaft_x+side*.420,shaft_y,8.014,.065,.043),
        (1,shaft_x+side*.419,shaft_y,8.235,.006,.008),
    ], gold, regalia)
sweep("Long central trident tine", [
    (0,shaft_x,shaft_y,7.20,.079,.067),(.36,shaft_x,shaft_y,7.70,.060,.048),
    (.65,shaft_x,shaft_y,8.024,.052,.045),(.81,shaft_x,shaft_y,8.15,.096,.055),
    (.91,shaft_x,shaft_y,8.29,.052,.033),(1,shaft_x,shaft_y,8.50,.005,.006),
], gold, regalia)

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


scene.camera = camera("White king portrait", (2.5,-18,6.50), (-.31,0,4.23), 9.42)
camera("Poseidon three-quarter inspection", (-10.1,-15,7.6), (-.24,0,4.23), 9.48)
scene.render.engine = "CYCLES"
scene.cycles.samples = 24 if DRAFT else 96
scene.cycles.adaptive_threshold = .022
scene.cycles.use_denoising = False
scene.view_settings.view_transform = "AgX"
scene.render.resolution_x = 480 if DRAFT else 960
scene.render.resolution_y = 600 if DRAFT else 1200
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = "//docs/images/dragon-white-king.png"

bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = None
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.overlay.show_overlays = False
            view.shading.color_type = "MATERIAL"
            view.region_3d.view_perspective = "CAMERA"

if DRAFT:
    scratch = ROOT.parent / "scratch"
    scratch.mkdir(exist_ok=True)
    scene.render.filepath = str(scratch / "dragon-king-draft.png")
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from dragon_board import refresh_board_piece

    refresh_board_piece(scene, king)
    if previous_king:
        bpy.data.collections.remove(previous_king)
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
