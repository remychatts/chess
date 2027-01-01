"""Build the alternative white queen with Blender 4.3.

From the repository root:
    blender -b -t 3 -P scripts/dragon_queen.py
Pass -- --draft for a smaller render without saving the .blend.
"""

import sys
from math import cos, exp, pi, sin, sqrt
from pathlib import Path
from random import Random
from tempfile import NamedTemporaryFile

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
DRAFT = "--draft" in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else False
TAU = 2 * pi

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "White queen • Dragon and magic set"
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.01
scene.unit_settings.length_unit = "MILLIMETERS"


def collection(name, parent):
    group = bpy.data.collections.new(name)
    parent.children.link(group)
    return group


queen = collection("White queen • Elven sorceress", scene.collection)
studio = collection("Portrait studio", scene.collection)
group = queen


def material(name, color, roughness, metal=0.0, coat=0.0):
    result = bpy.data.materials.new(name)
    result.diffuse_color = (*color, 1)
    result.use_nodes = True
    shader = result.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Coat Weight"].default_value = coat
    shader.inputs["Coat Roughness"].default_value = 0.19
    return result


ivory = material("Glazed ivory porcelain", (0.89, 0.80, 0.65), .23, coat=.30)
face = material("Warm ivory portrait glaze", (.92, .80, .66), .28, coat=.21)
hair = material("Pearl hair glaze", (.88, .81, .72), .24, coat=.32)
pearl = material("Pearl highlight", (.98, .92, .82), .26, coat=.22)
ear = material("Warm pearlescent ear recess", (.72, .54, .36), .32, coat=.15)
lip = material("Rose ivory lips", (.72, .52, .39), .31, coat=.14)
crease = material("Warm face accents", (.36, .23, .16), .35)
freckle = material("Golden porcelain freckles", (.52, .34, .16), .32)
brow = material("Champagne brows", (.40, .28, .18), .33)
liner = material("Espresso lash glaze", (.045, .023, .026), .30)
eye_white = material("Eye porcelain", (.96, .89, .76), .22, coat=.42)
iris_edge = material("Amethyst limbal ring", (.09, .038, .145), .24, coat=.30)
iris_colors = [
    material("Amethyst iris • %d" % n, (.20 + .027*n, .075 + .017*n, .33 + .041*n), .23, coat=.38)
    for n in range(7)
]
pupil = material("Black violet pupil", (.016, .008, .022), .19, coat=.45)
gleam = material("Eye catchlight", (.99, .96, 1.0), .15)
blue = material("Cobalt enamel", (.017, .047, .28), .23, .11, .42)
lining = material("Midnight blue lining", (.012, .024, .105), .30, .10, .24)
gold = material("Polished antique gold", (.80, .48, .15), .25, .77, .23)
sapphire = material("Faceted sapphire", (.022, .12, .51), .16, .34, .58)
sapphire_light = material("Blue fire facets", (.053, .26, .68), .16, .33, .58)
sapphire_dark = material("Deep sapphire facets", (.011, .036, .24), .20, .39, .48)


def mesh(name, verts, polys, finish, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], polys)
    data.update()
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    if finish:
        data.materials.append(finish)
    for polygon in data.polygons:
        polygon.use_smooth = smooth
    return obj


def grid(name, fn, rows, columns, finish, loop=False, caps=False, reverse=False):
    width = columns if loop else columns + 1
    verts = [fn(i / rows, j / columns) for i in range(rows + 1) for j in range(width)]
    polys = []
    for i in range(rows):
        for j in range(columns):
            a = i * width + j
            b = i * width + (j + 1) % width
            polys.append((a, b, b + width, a + width))
    if caps:
        polys.extend([tuple(reversed(range(width))), tuple(range(rows * width, len(verts)))])
    if reverse:
        polys = [tuple(reversed(poly)) for poly in polys]
    return mesh(name, verts, polys, finish)


def stroke(name, points, radius, finish, loop=False, weights=None):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 10
    data.bevel_depth = radius
    data.bevel_resolution = 3
    data.use_fill_caps = True
    spline = data.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for i, (bp, point) in enumerate(zip(spline.bezier_points, points)):
        bp.co = point
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        if weights is not None:
            bp.radius = weights[i]
    spline.use_cyclic_u = loop
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    data.materials.append(finish)
    return obj


def ball(name, xyz, scale, finish, segments=28, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=xyz)
    obj = bpy.context.object
    obj.name = name
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    group.objects.link(obj)
    obj.scale = scale
    obj.data.materials.append(finish)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def interpolate(keys, x):
    """Sample a cubic profile with tangents estimated from adjacent keys."""
    if x <= keys[0][0]:
        return keys[0][1:]
    if x >= keys[-1][0]:
        return keys[-1][1:]
    i = next(i for i in range(len(keys) - 1) if keys[i + 1][0] >= x)
    before, a, b, after = (keys[max(0, i - 1)], keys[i], keys[i + 1],
                             keys[min(len(keys) - 1, i + 2)])
    span = b[0] - a[0]
    t = (x - a[0]) / span
    return tuple(
        (2*t**3 - 3*t*t + 1)*a[j] + (t**3 - 2*t*t + t)*span*(b[j] - before[j])/(b[0] - before[0])
        + (-2*t**3 + 3*t*t)*b[j] + (t**3 - t*t)*span*(after[j] - a[j])/(after[0] - a[0])
        for j in range(1, len(a))
    )


def radial(radius, theta, z):
    return radius * sin(theta), -radius * cos(theta), z


def turned(name, profile, finish):
    return grid(name, lambda u, v: radial(*lathe_point(profile, u, v)), 96, 144, finish, True, True)


def lathe_point(profile, u, v):
    z = profile[0][0] + u * (profile[-1][0] - profile[0][0])
    radius, = interpolate(profile, z)
    return radius, TAU * v, z


def ring(name, radius, z, thickness, finish):
    return stroke(name, [radial(radius, TAU*j/48, z) for j in range(48)], thickness, finish, True)


def leaf(name, start, end, width, surface, lift=.019):
    """A raised, pointed leaf with a central ridge on a mapped surface."""
    a, b = Vector(start), Vector(end)
    tangent = (b - a).normalized()
    normal = Vector((-tangent.y, tangent.x))
    def point(u, v):
        t = .001 + .998*u
        w = (sin(pi*t)**.88) * width
        uv = a.lerp(b, t) + normal*w*cos(TAU*v)
        ridge = lift*sin(pi*t)*sin(TAU*v) + .004
        return surface(*uv, ridge)
    grid(name, point, 12, 12, gold, True, True)


group = collection("01 • Turned pedestal", queen)
turned("Attic foot", [
    (0, 1.34), (.024, 1.43), (.065, 1.479), (.12, 1.50), (.19, 1.488),
    (.245, 1.436), (.29, 1.348), (.319, 1.321), (.37, 1.314)
], ivory)
turned("Cobalt frieze", [(.31, 1.33), (.37, 1.338), (.43, 1.314), (.56, 1.266),
                         (.63, 1.255), (.67, 1.267)], blue)
turned("Shoulder and upper plinth", [
    (.625, 1.25), (.671, 1.275), (.718, 1.285), (.76, 1.253), (.79, 1.168),
    (.828, 1.14), (.876, 1.156), (.923, 1.223), (.977, 1.263), (1.02, 1.248),
    (1.072, 1.154), (1.115, 1.105), (1.16, 1.16), (1.22, 1.24), (1.275, 1.245),
    (1.315, 1.188)
], ivory)
for z, radius, tube in [
    (.334, 1.336, .017), (.375, 1.345, .012), (.644, 1.264, .014),
    (.933, 1.239, .012), (1.23, 1.250, .010)
]:
    ring("Gilt pedestal inlay", radius, z, tube, gold)


def frieze(x, z, lift=0):
    return radial(1.341 - .355*(z - .38) + lift, x / 1.30, z)


for i in range(16):
    x = i * TAU*1.3 / 16
    stroke("Frieze vine", [frieze(x + j*.025, .427 + .02*cos(j*pi/8), .007)
                           for j in range(-10, 11)], .009, gold)
    leaf("Palmette spear", (x, .423), (x, .602), .032, frieze)
    for side in (-1, 1):
        leaf("Palmette wing", (x + .028*side, .445), (x + .134*side, .545), .033, frieze)
        leaf("Garland leaflet", (x + .20*side, .436), (x + .234*side, .498), .016, frieze)
    ball("Garland bead", frieze(x + .257, .502, .009), (.013, .013, .013), gold, 12, 8)


group = collection("02 • Porcelain gown and enamel cloak", queen)
# Height, half-width, fore-and-aft radius, center offset.
gown_profile = [
    (1.17, 1.235, 1.103, .02), (1.33, 1.241, 1.103, .02), (1.65, 1.09, .96, .029),
    (2.25, .893, .798, .042), (3.04, .695, .626, .062), (3.84, .533, .474, .063),
    (4.49, .437, .369, .049), (5.03, .446, .356, .013),
    (5.43, .538, .364, .016), (5.70, .45, .319, .031), (5.88, .218, .206, .061),
]
# Height, half-width, depth, center offset, and opening half-angle.
cloak_profile = [
    (1.36, 1.63, 1.16, .042, .94), (1.62, 1.42, 1.066, .047, .9),
    (2.06, 1.175, .935, .053, .83), (2.73, .961, .791, .06, .74),
    (3.59, .788, .665, .077, .64), (4.41, .697, .549, .082, .51),
    (5.10, .683, .454, .070, .30), (5.47, .635, .467, .060, .15),
    (5.62, .529, .469, .054, .039), (5.76, .429, .362, .055, .43),
    (5.94, .25, .218, .057, .85)
]


def gown_surface(z, theta, lift=0):
    rx, ry, cy = interpolate(gown_profile, z)
    folds = 1 + .024*cos(10*theta) + .012*cos(17*theta)
    return (rx*folds + lift)*sin(theta), cy - (ry*folds + lift)*cos(theta), z


def cloak_surface(z, theta, lift=0):
    rx, ry, cy, opening = interpolate(cloak_profile, z)
    edge = (abs((theta + pi) % TAU - pi) - opening) / (pi - opening)
    ripple = (.024*cos(8*theta + .23*sin(z*1.9)) + .018*cos(13*theta - z*.97))
    drape = (1 - .66*exp(-((z - 5.6)/.27)**2))*ripple
    drape += .032*exp(-((edge-.085)/.058)**2)
    hem = exp(-(z-1.36)*4.9)*(.055*cos(5*theta) + .035*cos(9*theta))
    return (rx*(1+drape) + lift)*sin(theta), cy - (ry*(1+drape) + lift)*cos(theta), z + hem


grid("Fluted porcelain underdress", lambda u, v: gown_surface(1.17 + 4.71*u, TAU*v),
     144, 144, ivory, True, True)


def cape(u, v):
    z = 1.36 + 4.58*u
    opening = interpolate(cloak_profile, z)[3]
    return cloak_surface(z, opening + v*(TAU - 2*opening))


mantle = grid("Swept cobalt mantle", cape, 164, 176, blue)
mantle.data.materials.append(lining)
solid = mantle.modifiers.new("Rounded enamel shell", "SOLIDIFY")
solid.thickness = .055
solid.material_offset = 1
solid.material_offset_rim = 1
bevel = mantle.modifiers.new("Rolled enamel edge", "BEVEL")
bevel.width = .014
bevel.segments = 3

for side in (0, 1):
    stroke("Gilt opening welt", [cape(i/100, side) for i in range(101)], .024, gold)
stroke("Gilt hem welt", [cape(0, i/120) for i in range(121)], .029, gold)
stroke("Gilt collar edge", [cape(1, i/70) for i in range(71)], .020, gold)


def gown_embroidery(x, z, lift=0):
    rx = interpolate(gown_profile, z)[0]
    return gown_surface(z, x/rx, lift+.009)


stroke("Central gold vine", [gown_embroidery(.012*sin(i*.37), 1.35+i*.043)
                             for i in range(90)], .009, gold)
for i in range(11):
    z = 1.48 + i*.324
    width = .133 - .0045*i
    for side in (-1, 1):
        leaf("Gown vine leaflet", (0, z), (side*width, z+.177), .034 - .0011*i, gown_embroidery)
        if i % 2 == 0:
            leaf("Gown vine bud", (0, z+.12), (.007, z+.31), .025, gown_embroidery)
stroke("Gilt dress hem", [gown_surface(1.36, TAU*j/100, .010) for j in range(100)], .011, gold, True)
for j in range(28):
    x = (j - 14)*.242
    stroke("Dress hem scroll", [gown_embroidery(x + .11*sin(t*pi/10), 1.39 + .011*t)
                                for t in range(11)], .007, gold)
    leaf("Dress hem leaflet", (x, 1.40), (x+.065, 1.54), .018, gown_embroidery)


for side in (-1, 1):
    def mantle_embroidery(x, z, lift=0):
        return cloak_surface(z, side*(interpolate(cloak_profile, z)[3] + x), lift+.008)
    stroke("Mantle corner vine", [mantle_embroidery(.055+.20*(1-t/24)**2, 1.49+.034*t)
                                  for t in range(25)], .011, gold)
    for i in range(6):
        t = i/6
        x, z = .055+.20*(1-t)**2, 1.49+.816*t
        leaf("Mantle laurel", (x, z), (x+.12-.052*t, z+.16), .024, mantle_embroidery)
        if i < 4:
            leaf("Mantle laurel return", (x, z), (x-.05, z+.148), .020, mantle_embroidery)
    for j in range(8):
        ball("Mantle border seed", mantle_embroidery(.31 + .075*j, 1.51, .005),
             (.017, .014, .015), gold, 12, 8)


def jewel(name, x, y, z, w, h, depth, petals=8):
    outline = [(x+w*sin(TAU*j/petals), y, z+h*cos(TAU*j/petals)) for j in range(petals)]
    crown = [(x+(p[0]-x)*.48, y-depth, z+(p[2]-z)*.52) for p in outline]
    polys = [tuple(reversed(range(petals))), tuple(range(petals, 2*petals))]
    for j in range(petals):
        k = (j+1) % petals
        polys.extend([(j, k, petals+j), (k, petals+k, petals+j)])
    obj = mesh(name, outline+crown, [tuple(reversed(poly)) for poly in polys], sapphire, False)
    for finish in (sapphire_light, sapphire_dark):
        obj.data.materials.append(finish)
    for poly in obj.data.polygons:
        poly.material_index = (0, 0, 2, 1, 0)[poly.index % 5]
    return obj


group = collection("03 • Sapphire clasp and diadem", queen)
clasp_y = -.469
ball("Clasp backplate", (0, clasp_y+.007, 5.615), (.109, .041, .125), gold)
for w, h, tube in ((.108, .126, .013), (.080, .097, .012)):
    stroke("Clasp bezel", [(w*sin(TAU*j/24), clasp_y-.036, 5.615+h*cos(TAU*j/24))
                            for j in range(24)], tube, gold, True)
jewel("Clasp sapphire", 0, clasp_y-.038, 5.615, .066, .084, .048)
for a in range(8):
    theta = a*TAU/8
    ball("Clasp setting bead", (.109*sin(theta), clasp_y-.034, 5.615+.126*cos(theta)),
         (.015, .015, .015), gold, 12, 8)

group = collection("04 • Sculpted porcelain portrait", queen)
neck = [(5.69, .248, .198, .060), (5.89, .213, .169, .073),
        (6.13, .184, .151, .084), (6.39, .223, .188, .082)]
head = [
    (6.245, .050, .094, -.117), (6.29, .165, .198, -.075), (6.35, .284, .278, -.033),
    (6.44, .384, .343, -.009), (6.55, .445, .384, .020), (6.68, .470, .408, .034),
    (6.80, .476, .417, .046), (6.94, .468, .422, .061), (7.08, .409, .391, .081),
    (7.19, .279, .282, .094), (7.245, .085, .103, .097), (7.252, .004, .006, .097)
]


def oval(profile, z, theta):
    rx, ry, cy = interpolate(profile, z)
    return rx*sin(theta), cy-ry*cos(theta), z


def gaussian(x, z, cx, cz, wx, wz):
    return exp(-((x-cx)/wx)**2-((z-cz)/wz)**2)


def facial_relief(x, z):
    a = abs(x)
    return (
        .083*gaussian(x, z, 0, 6.635, .073, .143)
        + .072*gaussian(x, z, 0, 6.560, .078, .051)
        + .027*gaussian(a, z, .057, 6.545, .047, .031)
        + .051*gaussian(a, z, .269, 6.575, .135, .109)
        - .034*gaussian(a, z, .21, 6.720, .147, .083)
        + .027*gaussian(a, z, .196, 6.832, .147, .061)
        + .028*gaussian(x, z, 0, 6.455, .113, .047)
        + .025*gaussian(x, z, 0, 6.345, .111, .048)
    )


def head_point(z, theta):
    x, y, z = oval(head, z, theta)
    return x, y - facial_relief(x, z)*max(0, cos(theta))**3, z


def face_y(x, z):
    rx, ry, cy = interpolate(head, z)
    factor = sqrt(max(0, 1-(x/rx)**2))
    return cy-ry*factor-facial_relief(x, z)*factor**3


grid("Long porcelain neck", lambda u, v: oval(neck, 5.69+.70*u, TAU*v), 48, 72, face, True, True)
grid("Sculpted head • cheekbones, nose and chin", lambda u, v: head_point(6.245+1.007*u, TAU*v),
     174, 216, face, True, True)


def swept_points(keys, u, v, grooves=0):
    x, y, z, width, depth = interpolate(keys, u)
    previous = Vector(interpolate(keys, max(0, u-.001))[:3])
    following = Vector(interpolate(keys, min(1, u+.001))[:3])
    tangent = (following-previous).normalized()
    outward = Vector((0, -1, 0))
    across = tangent.cross(outward).normalized()
    front = across.cross(tangent).normalized()
    angle = TAU*v
    scallop = 1+grooves*cos(9*angle+1.2*sin(u*5))
    return Vector((x, y, z)) + across*(width*cos(angle)*scallop) + front*(depth*sin(angle)*scallop)


for side in (-1, 1):
    outer_ear = [
        (0, side*.369, .026, 6.606, .083, .075),
        (.24, side*.478, .010, 6.698, .121, .075),
        (.56, side*.603, .002, 6.861, .091, .058),
        (.82, side*.697, .015, 7.003, .045, .033),
        (1, side*.798, .029, 7.151, .008, .008),
    ]
    grid("Pointed elven ear", lambda u, v: swept_points(outer_ear, u, v),
         48, 42, face, True, True, reverse=True)
    inner = [(0, side*.451, -.047, 6.682, .012, .016),
             (.34, side*.535, -.057, 6.777, .058, .025),
             (.70, side*.656, -.036, 6.946, .046, .013),
             (1, side*.749, .009, 7.083, .003, .005)]
    grid("Inset ear concha", lambda u, v: swept_points(inner, u, v), 28, 30, ear, True, True, reverse=True)
    stroke("Ivory ear ridge", [(side*.467,-.081,6.692), (side*.501,-.082,6.768),
                               (side*.590,-.066,6.861), (side*.696,-.026,6.984)],
           .022, ivory, weights=(.35, .76, .69, .12))


def eye_limits(q):
    taper = max(0, 1-q*q)**.64
    line = .022*q
    return line - .049*taper, line + .079*taper


def eye_point(side, q, h, offset=0):
    x = side*(.222+.145*q)
    z = 6.715+h
    low, high = eye_limits(q)
    relative = (h-low)/(high-low) if high > low else .5
    bulge = .046*max(0, 1-q*q)**.61*max(0, sin(pi*relative))**.62
    return x, face_y(x, z) - bulge - .010 - offset, z


for side in (-1, 1):
    def almond(u, v):
        q = -.998 + 1.996*u
        lo, hi = eye_limits(q)
        return eye_point(side, q, lo+(hi-lo)*v)
    grid("Almond eye porcelain", almond, 54, 24, eye_white, reverse=side > 0)
    for upper in (False, True):
        points = []
        weights = []
        skin_points = []
        for i in range(27):
            q = -.997 + 1.994*i/26
            x, y, z = eye_point(side, q, eye_limits(q)[upper], .004)
            points.append((x, y, z))
            weights.append(.30 + (.68+.12*q)*max(0, sin(pi*i/26))**.54)
            skin_points.append((x, y+.010, z+(.009 if upper else -.008)))
        stroke("Sculpted eyelid", skin_points, .017, face, weights=weights)
        stroke("Painted upper lashes" if upper else "Fine lower lash line", points,
               .014 if upper else .006, liner if upper else brow, weights=weights)

    def painted_disc(name, radius_x, radius_z, z0, finish, lift, flecks=False):
        def point(u, v):
            a = TAU*v
            q = -.09 + u*radius_x*cos(a)/.145
            lo, hi = eye_limits(q)
            h = min(hi-.002, max(lo+.002, z0+radius_z*u*sin(a)))
            return eye_point(side, q, h, lift)
        obj = grid(name, point, 15, 104, finish, True, reverse=side > 0)
        if flecks:
            rng = Random(77)
            ray_colors = [rng.randrange(len(iris_colors)) for _ in range(104)]
            for color in iris_colors:
                obj.data.materials.append(color)
            for poly in obj.data.polygons:
                poly.material_index = 1 + ray_colors[poly.index % 104]
        return obj

    painted_disc("Amethyst limbal ring", .071, .071, .014, iris_edge, .004)
    painted_disc("Amethyst iris striations", .062, .063, .014, iris_colors[2], .008, True)
    painted_disc("Dark round pupil", .033, .040, .019, pupil, .012)
    for q, z, radius in ((-.21*side-.09, .046, .014), (.072*side-.09, -.005, .006)):
        ball("Glaze catchlight", eye_point(side, q, z, .018),
             (radius, .005, radius), gleam, 16, 10)

    for i in range(3):
        q = .79 + .083*i
        x, y, z = eye_point(side, q, eye_limits(q)[1], .002)
        stroke("Flared upper lash", [(x,y,z), (x+side*.019,y+.005,z+.007),
                                     (x+side*(.032+.006*i),y+.014,z+.026)],
               .009, liner, weights=(.85, .64, .12))
    points = []
    for x, z in ((.096, 6.825), (.151, 6.863), (.223, 6.870), (.292, 6.855), (.353, 6.827)):
        points.append((side*x, face_y(x, z)-.009, z))
    stroke("Tapered champagne eyebrow", points, .018, brow, weights=(.33,.92,.92,.63,.08))
    stroke("Nostril shadow", [(side*x, face_y(x,z)-.0025, z) for x,z in
                              ((.037,6.535),(.053,6.540),(.069,6.537))],
           .0053, crease, weights=(.35,.83,.25))
    rng = Random(117 + side)
    for j in range(21):
        x = side*rng.uniform(.085,.361)
        z = rng.uniform(6.554,6.632)
        radius = rng.uniform(.003,.007)
        ball("Fired gold freckle", (x, face_y(x,z)-.001, z),
             (radius, .003, radius*.76), freckle, 10, 6)


def mouth(x):
    return 6.438 + .014*(abs(x)/.099)**1.7 + .005*exp(-(x/.021)**2)


def lip_point(u, v, upper):
    x = (u-.5)*.198
    shape = max(0, sin(pi*u))**.8
    height = .018 if upper else -.023
    if upper:
        height *= .78 + .33*exp(-((abs(x)-.032)/.018)**2)
    z = mouth(x)+height*shape*v
    return x, face_y(x, z) - (.006*(1-v) + .013*sin(pi*v))*shape, z


for upper in (False, True):
    grid("Sculpted lip", lambda u, v: lip_point(u, v, upper), 56, 12, lip, reverse=upper)
stroke("Subtle smile", [(x,face_y(x,mouth(x))-.009,mouth(x)) for x in
                        [i*.006 for i in range(-16,17)]],
       .0053, crease, weights=[.18+.72*sin(pi*i/32)**.7 for i in range(33)])


group = collection("05 • Centre-parted pearl hair", queen)
ball("Back of coiffure", (0, .204, 6.72), (.501, .372, .567), hair, 64, 40)


def lock(name, keys, grooves=.055, threads=True):
    grid(name, lambda u, v: swept_points(keys, u, v, grooves), 96, 48, hair, True, True, reverse=True)
    if threads:
        for offset in (.112, .162, .213, .264, .317, .376):
            params = [.047+.906*i/28 for i in range(29)]
            stroke("Flowing pearl ridge",
                   [swept_points(keys, t, offset, grooves) for t in params], .0052, pearl,
                   weights=[.24+.68*max(0, sin(pi*i/28))**.58 for i in range(29)])


for side in (-1, 1):
    for j in range(5):
        x = .13+j*.107
        y = .441-j*.062
        lock("Long layered back wave", [
            (0, side*x*.38, .208, 7.271-j*.018, .025, .018),
            (.17, side*x*.81, y+.04, 6.91, .148, .119),
            (.39, side*(x+.068), y+.084, 6.32, .178, .133),
            (.57, side*(x+.262), y+.056, 5.78, .181, .141),
            (.76, side*(x+.28), y+.012, 5.28, .167, .120),
            (.91, side*(x+.20), y-.005, 4.83+j*.032, .105, .083),
            (1, side*(x+.29), y-.08, 4.55+j*.069, .006, .008)
        ], threads=False)

    wave = .035 if side == 1 else 0
    lock("Outer sweeping side lock", [
        (0, side*.090, -.017, 7.277, .045, .026),
        (.14, side*.365, -.084, 7.104, .127, .105),
        (.29, side*.477, -.094, 6.688, .129, .115),
        (.44, side*.506, -.098, 6.255, .142, .121),
        (.61, side*(.772+wave), -.078, 5.825, .174, .138),
        (.75, side*(.856+wave), -.074, 5.452, .157, .134),
        (.90, side*.734, -.088, 4.864, .096, .095),
        (1, side*.881, -.116, 4.626+wave, .008, .012)
    ])
    lock("Front face-framing S curl", [
        (0, side*.013, -.153, 7.275, .016, .025),
        (.10, side*.223, -.236, 7.190, .106, .087),
        (.21, side*.383, -.246, 6.985, .108, .094),
        (.34, side*.473, -.252, 6.690, .115, .102),
        (.46, side*.392, -.245, 6.381, .119, .106),
        (.58, side*.437, -.295, 6.124+wave, .120, .108),
        (.73, side*(.642+wave), -.370, 5.783, .135, .114),
        (.86, side*(.750+wave), -.382, 5.416, .117, .106),
        (.95, side*.718, -.326, 5.181, .061, .064),
        (1, side*.646, -.277, 5.046+wave, .008, .009)
    ])
    lock("Loose pearl ribbon", [
        (0, side*.394, .049, 6.799, .028, .035),
        (.24, side*.538, .067, 6.343, .087, .085),
        (.46, side*.731, .016, 5.967, .111, .090),
        (.65, side*.913, -.025, 5.564, .118, .091),
        (.83, side*.859, -.084, 5.189, .082, .068),
        (.94, side*.817, -.094, 4.834, .048, .048),
        (1, side*.959, -.108, 4.689+wave, .005, .008)
    ])


group = bpy.data.collections["03 • Sapphire clasp and diadem"]
for side in (-1, 1):
    def crown_stroke(name, coords, thickness):
        stroke(name, [(side*x,y,z) for x,y,z in coords], thickness, gold)
    crown_stroke("Diadem • upper swept band", [
        (.023,-.393,7.178), (.109,-.402,7.161), (.222,-.380,7.112),
        (.337,-.354,7.061), (.422,-.307,7.045), (.489,-.229,7.087)], .015)
    crown_stroke("Diadem • lower swept band", [
        (.029,-.417,6.997), (.155,-.407,7.053), (.257,-.390,7.069),
        (.345,-.352,7.091), (.437,-.290,7.092), (.489,-.229,7.087)], .012)
    crown_stroke("Diadem • curling temple tip", [
        (.388,-.331,7.071), (.454,-.275,7.019), (.502,-.207,7.000),
        (.509,-.180,7.036), (.489,-.229,7.087)], .011)
    stroke("Crown marquise prong", [(0,-.430,7.243), (side*.055,-.444,7.164),
                                  (side*.096,-.453,7.095), (side*.058,-.460,7.022),
                                  (0,-.461,6.964)], .015, gold, weights=(.51,1,1,1,.54))
jewel("Diadem marquise sapphire", 0, -.451, 7.104, .055, .104, .032)
for z in (6.977, 7.220):
    ball("Diadem setting bead", (0,-.443,z), (.021,.017,.023), gold, 18, 12)


group = studio
stage = material("Warm gray sweep", (.52,.488,.451), .37)
mesh("Studio floor", [(-200,-200,-.015),(200,-200,-.015),(200,200,-.015),(-200,200,-.015)],
     [(0,1,2,3)], stage)
world = bpy.data.worlds.new("Neutral studio bounce")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (.49,.54,.63,1)
world.node_tree.nodes["Background"].inputs[1].default_value = .36
scene.world = world


def aim(obj, target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z", "Y").to_euler()


def area(name, location, target, energy, size, color, shape="DISK", height=None):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = shape
    data.size = size
    if height is not None:
        data.size_y = height
    data.color = color
    obj = bpy.data.objects.new(name, data)
    studio.objects.link(obj)
    obj.location = location
    aim(obj, target)


area("Large porcelain key", (-4,-6,10), (0,0,4.3), 870, 4.9, (1,.91,.80))
area("Cool vertical fill", (4.7,-3.7,6.6), (0,0,4.4), 470, 2.8, (.78,.87,1), "RECTANGLE", 6.2)
area("Warm hair rim", (-2,3.1,8.9), (0,0,5), 905, 3.6, (1,.88,.73))
area("Background wash", (1.5,4.7,8.0), (0,6.4,0), 710, 7.6, (1,.94,.87))
area("Soft frontal card", (.6,-7.1,4.6), (0,0,5.2), 140, 3.6, (1,.96,.91))


def camera(name, location, target, scale):
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = scale
    obj = bpy.data.objects.new(name, data)
    studio.objects.link(obj)
    obj.location = location
    aim(obj, target)
    return obj


scene.camera = camera("White queen portrait", (2.04,-18,6.64), (0,0,3.64), 8.24)
camera("Three-quarter sculpt inspection", (9.2,-15,7.6), (0,0,3.66), 8.30)
scene.render.engine = "CYCLES"
scene.cycles.samples = 22 if DRAFT else 144
scene.cycles.adaptive_threshold = .014
scene.cycles.use_denoising = False
scene.view_settings.view_transform = "AgX"
scene.render.resolution_x = 520 if DRAFT else 960
scene.render.resolution_y = 650 if DRAFT else 1200
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"

bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = None
for workspace in bpy.data.workspaces:
    for screen in workspace.screens:
        for region in screen.areas:
            if region.type == "VIEW_3D":
                view = region.spaces.active
                view.overlay.show_overlays = False
                view.shading.type = "MATERIAL"
                view.region_3d.view_distance = 9.8
                view.region_3d.view_location = (0, 0, 3.65)
                view.region_3d.view_rotation = scene.camera.rotation_euler.to_quaternion()
                view.region_3d.view_perspective = "ORTHO"

scene.render.filepath = "//docs/images/dragon-white-queen.png"
if DRAFT:
    scene.render.filepath = str(ROOT.parent / "scratch" / "dragon-queen-draft.png")
else:
    set_file = ROOT / "dragon-magic-chess.blend"
    if set_file.exists():
        with bpy.data.libraries.load(str(set_file)) as (source, target):
            target.scenes = [name for name in source.scenes if name != scene.name]
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from dragon_board import refresh_board_piece

    refresh_board_piece(scene, queen)
    bpy.context.preferences.filepaths.save_version = 0
    # Blender won't save over a file opened as an append library.
    with NamedTemporaryFile(dir=set_file.parent, suffix=".blend", delete=False) as temp:
        staged_file = Path(temp.name)
    try:
        bpy.ops.wm.save_as_mainfile(filepath=str(staged_file), compress=True)
        staged_file.replace(set_file)
    finally:
        staged_file.unlink(missing_ok=True)
bpy.ops.render.render(write_still=True)
