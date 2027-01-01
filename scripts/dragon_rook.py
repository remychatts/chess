"""Build the Dragon and Magic white rook with Blender 4.3.

From the repository root:
    blender -b -P scripts/dragon_rook.py
Pass -- --draft to render a smaller preview without saving the set.
"""

import sys
from math import cos, pi, sin, tau
from pathlib import Path
from tempfile import NamedTemporaryFile

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parent.parent
SET_FILE = ROOT / "dragon-magic-chess.blend"
ROOK_SCENE = "White rook • Dragon and magic set"
QUEEN_SCENE = "White queen • Dragon and magic set"
DRAFT = "--" in sys.argv and "--draft" in sys.argv[sys.argv.index("--") + 1:]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = ROOK_SCENE
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = .01
scene.unit_settings.length_unit = "MILLIMETERS"

with bpy.data.libraries.load(str(SET_FILE)) as (source, target):
    target.scenes = [name for name in source.scenes if name != ROOK_SCENE]
queen_scene = bpy.data.scenes[QUEEN_SCENE]
queen = queen_scene.collection.children["White queen • Elven sorceress"]


def collection(name, parent):
    result = bpy.data.collections.new(name)
    parent.children.link(result)
    return result


rook = collection("White rook • Archer", scene.collection)
base = collection("01 • Turned pedestal", rook)
for obj in queen.children["01 • Turned pedestal"].objects:
    base.objects.link(obj.copy())

costume = collection("02 • Boots, tunic and cape", rook)
portrait = collection("03 • Porcelain portrait and braided bob", rook)
equipment = collection("04 • Recurve, quiver and fittings", rook)
studio = collection("Portrait studio", scene.collection)


def glaze(name, rgb, roughness=.32, metallic=0, coat=.24):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Coat Weight"].default_value = coat
    return mat


skin = bpy.data.materials["Warm ivory portrait glaze"]
ivory = bpy.data.materials["Glazed ivory porcelain"]
pearl = bpy.data.materials["Pearl highlight"]
gold = bpy.data.materials["Polished antique gold"]
cobalt = bpy.data.materials["Cobalt enamel"]
lining = bpy.data.materials["Midnight blue lining"]
hair = bpy.data.materials["Pearl hair glaze"]
gem = bpy.data.materials["Faceted sapphire"]
biscuit = glaze("Archer • warm biscuit porcelain", (.77, .689, .544), .34)
silver = glaze("Archer • pale metal", (.62, .65, .67), .27, .65)


def mesh(name, vertices, faces, mat, group, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    data.materials.append(mat)
    for face in data.polygons:
        face.use_smooth = smooth
    return obj


def surface(name, point, rows, columns, mat, group, closed=False, caps=False):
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
    return mesh(name, vertices, faces, mat, group)


def stroke(name, points, radius, mat, group, taper=None, loop=False, straight=False):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 8
    data.bevel_depth = radius
    data.bevel_resolution = 3
    data.use_fill_caps = True
    spline = data.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for i, (point, co) in enumerate(zip(spline.bezier_points, points)):
        point.co = co
        point.handle_left_type = point.handle_right_type = "VECTOR" if straight else "AUTO"
        if taper:
            point.radius = taper[i]
    spline.use_cyclic_u = loop
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    data.materials.append(mat)
    return obj


def oval(name, location, scale, mat, group, turn=0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=location)
    obj = bpy.context.object
    obj.name = name
    group.objects.link(obj)
    for old in list(obj.users_collection):
        if old != group:
            old.objects.unlink(obj)
    obj.scale = scale
    obj.rotation_euler.z = turn
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def shell(obj, thickness, inner=None):
    modifier = obj.modifiers.new("Ceramic thickness", "SOLIDIFY")
    modifier.thickness = thickness
    if inner:
        obj.data.materials.append(inner)
        modifier.material_offset = modifier.material_offset_rim = 1


def loft(name, rings, mat, group, flutes=0):
    def point(u, v):
        x, y, z, rx, ry = rings[round(u * (len(rings) - 1))]
        angle = tau*v
        ripple = 1 + flutes*(.65*cos(7*angle + 3*u) + .35*sin(11*angle - 2*u))
        return x + rx*ripple*cos(angle), y + ry*ripple*sin(angle), z
    obj = surface(name, point, len(rings) - 1, 64, mat, group, closed=True, caps=True)
    modifier = obj.modifiers.new("Smooth carved profiles", "SUBSURF")
    modifier.levels = modifier.render_levels = 2
    return obj


# Keep the weight over the pedestal with both boots visibly planted.
for x, y, knee, turn in [(-.68, .12, -.48, -.26), (.61, -.09, .46, .63)]:
    oval("Boot toe", (x+.10*sin(turn), y-.16, 1.46), (.223,.393,.171), biscuit, costume, turn)
    oval("Boot sole", (x+.10*sin(turn), y-.16, 1.373), (.232,.404,.067), ivory, costume, turn)
    loft("Tall porcelain boot", [(x,y,1.39,.197,.221), (x,y+.03,1.64,.172,.181),
         (x*.96,y,1.96,.189,.189), (knee,y+.02,2.33,.226,.202),
         (knee,y+.025,2.57,.224,.210), (knee,y+.025,2.61,.221,.209)], biscuit, costume, .06)
    loft("Rolled boot cuff", [(knee,y+.025,z,rx,ry) for z,rx,ry in
         [(2.37,.22,.197),(2.405,.247,.224),(2.54,.246,.229),(2.59,.21,.195)]],
         ivory, costume)
    for i in range(4):
        z = 1.65 + .18*i
        mid = x + (knee-x)*i/5
        stroke("Carved boot crease", [(mid-.115,y-.119,z+.03), (mid,y-.174,z),
                                  (mid+.107,y-.137,z+.041)], .013, ivory,
               costume, (.16,.72,.14))

def skirt_point(u, v, lift=0):
    theta = tau*v
    ripple = .057*cos(7*theta + 2.4*u) + .035*sin(11*theta - u)
    x = -.30*(1-u) + (.94-.545*u + ripple*(1-u*.7) + lift)*sin(theta)
    y = .075 + (.60-.307*u + ripple*(1-u*.7) + lift)*-cos(theta)
    z = 2.62 + 1.2*u + (1-u)**2*(.24*sin(theta) + .09*cos(3*theta))
    return x, y, z


shell(surface("Windblown pleated tunic skirt", skirt_point, 42, 104, ivory, costume, closed=True), .047)
for u in (.035, .08):
    stroke("Gilt tunic hem", [skirt_point(u, j/64, .007) for j in range(64)], .012, gold, costume, loop=True)
loft("Fitted tunic", [(0,.06,3.64,.395,.305), (0,.05,3.82,.39,.30),
     (-.03,.04,4.06,.405,.295), (-.08,.02,4.33,.482,.322),
     (-.105,.0,4.62,.549,.303), (-.12,.0,4.82,.51,.267),
     (-.18,.0,4.96,.278,.215)], ivory, costume, .036)
loft("Waist belt", [(0,.052,z,rx,ry) for z,rx,ry in
     [(3.68,.395,.303),(3.71,.434,.329),(3.89,.435,.332),(3.92,.40,.306)]],
     biscuit, equipment)
stroke("Belt buckle", [(.02,-.288,3.726), (.22,-.273,3.73), (.22,-.28,3.884),
                       (.021,-.29,3.89)], .025, gold, equipment, loop=True, straight=True)
for i in range(5):
    oval("Belt rivet", (-.30+.052*i,-.237-.019*i,3.806), (.017,.014,.017), gold, equipment)


def cape_point(u, v):
    # The left edge flares to show the cobalt silhouette beside the ivory skirt.
    sweep = u**1.38
    x = -.14 + (v-.52)*(.99 + 1.37*sweep) - .68*sweep
    y = .34 + .51*u + .48*sweep*v - .52*(1-v)**5*u
    y += (.045 + .096*u)*sin(5.5*pi*v + 1.8*u)
    z = 4.92 - 2.89*u + sweep*(.70*(1-v)**3 - .19*sin(pi*v))
    z += .19*sin(pi*v)*(1-u) + .076*sweep*sin(6*pi*v)
    return x, y, z


shell(surface("Wind-swept cobalt cape", cape_point, 58, 72, cobalt, costume), .06, lining)
for edge in (0, 1):
    stroke("Gilt cape edge", [cape_point(i/28, edge) for i in range(29)], .019, gold, costume)
stroke("Gilt cape hem", [cape_point(1, i/40) for i in range(41)], .019, gold, costume)
stroke("Folded mantle collar", [(-.63,-.11,4.83), (-.53,-.26,4.96), (-.27,-.27,5.003),
       (.05,-.21,4.94), (.24,.04,4.94), (.2,.28,4.96), (-.32,.30,5.03)],
       .106, cobalt, costume, (.67,.86,.97,1,.99,.83,.60), loop=True)


# The portrait is turned along the arrow, with a short sculpted bob and braid.
head_pose = (Matrix.Translation((-.30,-.031,5.59)) @ Matrix.Rotation(1.16, 4, "Z")
             @ Matrix.Diagonal((.79,.80,.82,1)) @ Matrix.Translation((0,0,-6.73)))
for source in queen.children["04 • Sculpted porcelain portrait"].objects:
    if source.name.startswith(("Pointed elven ear", "Inset ear concha", "Ivory ear ridge")):
        continue
    obj = source.copy()
    obj.data = source.data.copy()
    portrait.objects.link(obj)
    obj.matrix_world = head_pose @ source.matrix_basis
oval("Human ear", head_pose @ Vector((-.421,.01,6.62)), (.07,.075,.096), skin, portrait)


def bob_point(u, v):
    theta = (v-.5)*tau
    front = max(0, cos(theta))
    end = 1.98 - .80*front**5 + .13*sin(theta)*front
    phi = .023 + (end-.023)*u
    ripple = (.012*cos(theta*34 + 2.3*u) + .008*cos(theta*19 - u))*sin(phi)
    return ((.523+ripple)*sin(phi)*sin(theta),
            .061-(.480+ripple)*sin(phi)*cos(theta),
            6.741+.592*cos(phi)-.39*max(0, u-.60)*(1-front**4))


shell(surface("Rounded short bob", lambda u,v: head_pose @ Vector(bob_point(u,v)),
              64, 144, hair, portrait, closed=True), .031)
for i in range(45):
    v = (i+.32)/45
    points = [head_pose @ Vector(bob_point(u, v+.021*sin(pi*u)))
              for u in (.26,.42,.58,.74,.88,.97)]
    stroke("Combed bob ridge", points, .011, pearl, portrait, (.08,.48,.69,.82,.70,.06))
for strand in range(3):
    points = []
    for i in range(70):
        t = i/69
        phase = t*8*tau + strand*tau/3
        theta = -.99+3.67*t
        point = Vector(((.481+.031*cos(phase))*sin(theta),
                        .07-(.445+.031*cos(phase))*cos(theta),
                        7.026 + .065*sin(pi*t) + .042*sin(phase)))
        points.append(head_pose @ point)
    stroke("Braided crown strand", points, .038, pearl if strand == 1 else hair,
           portrait, [min(1, .12+i/8, .23+(69-i)/9) for i in range(70)])


# Readable silhouettes for the two sleeves, wrapped forearm and curled fingers.
stroke("Extended sleeve", [( .23,-.034,4.65), (.45,-.106,4.71), (.79,-.25,4.79),
        (1.07,-.36,4.84), (1.31,-.46,4.87)], .213, ivory, costume, (1.23,1.10,.89,.76,.65))
stroke("Draw sleeve", [(-.43,-.015,4.72), (-.71,-.08,4.67), (-.99,-.23,4.68),
        (-.97,-.44,4.71), (-.70,-.55,4.78), (-.425,-.61,4.91)],
       .200, ivory, costume, (1.24,1.12,1,.91,.78,.64))
for side, points, width in [
    ("Bow", [(1.00,-.339,4.829), (1.18,-.419,4.856), (1.35,-.484,4.88)], .157),
    ("Draw", [(-.71,-.547,4.78), (-.58,-.576,4.84), (-.422,-.609,4.91)], .187),
]:
    stroke(side + " bracer", points, width, biscuit, equipment, (1.07,.94,.85))
    for end, factor in [(0,1.07), (2,.85)]:
        center = Vector(points[end])
        axis = (Vector(points[1])-center).normalized()
        lateral = axis.cross(Vector((0,0,1))).normalized()
        up = lateral.cross(axis)
        ring = [center+factor*width*(lateral*cos(tau*i/28)+up*sin(tau*i/28))
                for i in range(28)]
        stroke("Gold cuff trim", ring, .014, gold, equipment, loop=True)
for points in [
    [(.49,-.289,4.82), (.64,-.327,4.78), (.77,-.401,4.83)],
    [(.69,-.373,4.71), (.80,-.403,4.68), (.91,-.453,4.78)],
    [(-.94,-.423,4.82), (-.92,-.549,4.78), (-.85,-.615,4.74)],
    [(-.79,-.37,4.9), (-.80,-.487,4.9), (-.75,-.59,4.85)],
]:
    stroke("Carved sleeve folds", points, .016, pearl, costume, (.1,.82,.1))

oval("Bow hand", (1.432,-.488,4.88), (.149,.119,.154), skin, portrait)
oval("Draw hand", (-.331,-.619,4.963), (.160,.102,.102), skin, portrait)
for i in range(4):
    z = 4.785+.058*i
    stroke("Bow fingers", [(1.41,-.57,z),(1.495,-.597,z+.008),(1.55,-.559,z+.025),
                           (1.553,-.508,z+.032)], .034, skin, portrait, (.86,1,.90,.69))
    x = -.352+.038*i
    stroke("Draw fingers", [(x-.025,-.658,4.99),(x,-.703,4.962),(x+.037,-.694,4.932)],
           .027, skin, portrait, (1,.91,.67))
stroke("Bow thumb", [(1.342,-.519,4.954),(1.384,-.543,5.017),(1.476,-.52,5.022)],
       .041, skin, portrait, (.85,1,.69))
stroke("Draw thumb", [(-.399,-.611,4.983),(-.352,-.617,5.039),(-.275,-.643,5.045)],
       .035, skin, portrait, (.85,1,.69))

limbs = [(.70,-.477,3.31), (.79,-.477,3.55), (1.16,-.477,3.83),
         (1.44,-.477,4.20), (1.53,-.477,4.60), (1.50,-.477,4.88),
         (1.50,-.477,5.16), (1.46,-.477,5.58), (1.23,-.477,5.94),
         (.84,-.477,6.19), (.73,-.477,6.43)]
stroke("Ivory recurve", limbs, .089, ivory, equipment, (.22,.57,.78,.95,1,1,1,.95,.78,.57,.22))
stroke("Gilt bow spine", [(x+.025,y-.059,z) for x,y,z in limbs], .021, gold, equipment,
       (.15,.8,1,1,.75,.1,.72,1,1,.8,.15))
stroke("Taut bowstring", [limbs[0],(-.267,-.645,5.036),limbs[-1]], .013,
       silver, equipment, straight=True)
stroke("Nocked arrow", [(-.267,-.645,5.036),(1.967,-.557,5.021)], .023,
       gold, equipment, straight=True)
mesh("Silver arrowhead", [(1.90,-.56,5.022),(1.919,-.56,5.09),(2.138,-.552,5.022),
     (1.919,-.56,4.954),(1.956,-.59,5.022),(1.956,-.530,5.022)],
     [(i,(i+1)%4,4) for i in range(4)] + [((i+1)%4,i,5) for i in range(4)],
     silver, equipment, smooth=False)
for angle in (0, tau/3, 2*tau/3):
    mesh("Ivory arrow fletching", [(x,-.643+width*sin(angle),5.035+width*cos(angle))
         for x,width in [(-.24,.016),(-.196,.071),(.045,.059),(.12,.016)]],
         [(0,1,2,3)], skin, equipment, smooth=False)

stroke("Cross-body quiver strap", [(.255,-.219,4.785), (.17,-.298,4.53), (.025,-.32,4.29),
      (-.16,-.286,4.03), (-.35,-.238,3.8), (-.54,-.133,3.62)], .061, biscuit,
      equipment, (.77,.91,1,1,.9,.84))
for dx in (-.035, .035):
    stroke("Quiver strap stitching", [(.255+dx,-.266,4.785),(.17+dx,-.347,4.53),
           (.025+dx,-.372,4.29),(-.16+dx,-.338,4.03),(-.35+dx,-.285,3.8)],
           .008, gold, equipment, (.18,.76,.9,.8,.19))

quiver_foot = Vector((-.49,.17,2.99))
quiver_mouth = Vector((-1.13,.105,4.03))
quiver_axis = (quiver_mouth-quiver_foot).normalized()
quiver_cross = Vector((quiver_axis.z,0,-quiver_axis.x))
quiver_front = quiver_cross.cross(quiver_axis)
stroke("Tooled quiver", [quiver_foot,quiver_foot.lerp(quiver_mouth,.58),quiver_mouth],
       .206, biscuit, equipment, (.71,.91,1))
for t in (.07,.91,1):
    center = quiver_foot.lerp(quiver_mouth,t)
    ring = [.205*(.72+.30*t)*(cos(tau*i/32)*quiver_cross+sin(tau*i/32)*quiver_front)
            for i in range(32)]
    stroke("Quiver rim", [center+offset for offset in ring], .029, gold, equipment, loop=True)
for i, (a,b) in enumerate([(-.103,-.048), (-.039,.077), (.039,-.073), (.10,.030)]):
    nock = quiver_mouth + (.44+.051*i)*quiver_axis+a*quiver_cross+b*quiver_front
    stroke("Spare arrow shaft", [nock-.67*quiver_axis,nock], .017, ivory, equipment, straight=True)
    for direction in (quiver_cross, quiver_front):
        mesh("Quiver fletching", [nock+j*quiver_axis+w*direction for j,w in
             [(-.28,.009),(-.18,.057),(-.037,.054),(-.008,.009)]], [(0,1,2,3)],
             skin, equipment, smooth=False)

# A sapphire cabochon and paired dragon wings fasten the cobalt mantle.
clasp = Vector((-.58,-.291,4.974))
oval("Dragon clasp setting", clasp, (.089,.031,.083), gold, equipment)
oval("Sapphire clasp stone", clasp+Vector((0,-.027,0)), (.056,.028,.051), gem, equipment)
for flip in (-1,1):
    wing = [(0,0),(.125,.15),(.223,.147),(.169,.084),(.199,.051),
            (.129,.045),(.145,.010),(.077,.023),(.085,-.019)]
    vertices = [clasp + Vector((flip*x,-.019,z)) for x,z in wing]
    fan = mesh("Dragon wing relief", vertices, [tuple(range(len(wing)))], gold, equipment, smooth=False)
    shell(fan, .024)
    stroke("Dragon wing ribs", [clasp+Vector((flip*x,-.043,z)) for x,z in
           [(.018,.012),(.089,.048),(.145,.104),(.205,.14)]], .011, ivory, equipment)
stroke("Dragon tail scroll", [clasp+Vector((x,-.037,z)) for x,z in
       [(0,-.031),(-.026,-.087),(.043,-.115),(.085,-.077),(.05,-.064)]],
       .017, gold, equipment, (1,1,.8,.6,.15))

# Reuse the queen's lighting palette and stage with a camera suited to the bow silhouette.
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


scene.camera = camera("White rook portrait", (4.35,-18,5.25), (.02,0,3.22), 7.15)
camera("Archer side inspection", (-10.1,12.8,6.4), (0,0,3.24), 7.35)
scene.render.engine = "CYCLES"
scene.cycles.samples = 28 if DRAFT else 96
scene.cycles.adaptive_threshold = .015
scene.cycles.use_denoising = False
scene.view_settings.view_transform = "AgX"
scene.render.resolution_x = 480 if DRAFT else 960
scene.render.resolution_y = 600 if DRAFT else 1200
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = "//docs/images/dragon-white-rook.png"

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
    scene.render.filepath = str(scratch / "dragon-rook-draft.png")
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from dragon_board import refresh_board_piece

    refresh_board_piece(scene, rook)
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
