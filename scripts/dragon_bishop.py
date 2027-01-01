"""Sculpt the Dragon and Magic bishop pair and render their portraits.

Run blender -b -P scripts/dragon_bishop.py from the repository root.
Pass -- --draft to render small portraits without changing the set.
"""

import sys
from math import cos, pi, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
SET_FILE = ROOT / "dragon-magic-chess.blend"
sys.path.insert(0, str(ROOT / "scripts"))
from dragon_board import BISHOPS, make_board

DRAFT = "--" in sys.argv and "--draft" in sys.argv[sys.argv.index("--") + 1:]


def collection(name, parent):
    group = bpy.data.collections.new(name)
    parent.children.link(group)
    return group


def mesh(name, vertices, faces, material, group):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    data.materials.append(material)
    for face in data.polygons:
        face.use_smooth = True
    return obj


def oval(name, center, size, material, group, direction=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=28, location=center)
    obj = bpy.context.object
    bpy.context.scene.collection.objects.unlink(obj)
    group.objects.link(obj)
    obj.name = name
    obj.scale = size
    if direction is not None:
        obj.rotation_euler = Vector(direction).to_track_quat("Y", "Z").to_euler()
    obj.data.materials.append(material)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def cubic(a, b, c, d, t):
    u = 1 - t
    return a*u**3 + 3*b*u*u*t + 3*c*u*t*t + d*t**3


def sweep(name, coords, widths, material, group, depth=1):
    """Make a capped, tapered tube with a cubic centerline and radius."""
    a, b, c, d = map(Vector, coords)
    rows, sides = 32, 20
    vertices = []
    axis = Vector((0, 1, 0)) if abs((d-a).normalized().y) < .85 else Vector((1, 0, 0))
    for row in range(rows + 1):
        t = row / rows
        center = cubic(a, b, c, d, t)
        tangent = ((b-a)*(1-t)**2 + 2*(c-b)*t*(1-t) + (d-c)*t*t).normalized()
        across = axis.cross(tangent).normalized()
        up = tangent.cross(across)
        radius = cubic(*widths, t)
        vertices.extend(center + radius*(cos(angle)*across + depth*sin(angle)*up)
                        for angle in (tau*j/sides for j in range(sides)))
    faces = [(i*sides+j, i*sides+(j+1)%sides, (i+1)*sides+(j+1)%sides, (i+1)*sides+j)
             for i in range(rows) for j in range(sides)]
    faces.extend([tuple(reversed(range(sides))), tuple(range(rows*sides, (rows+1)*sides))])
    return mesh(name, vertices, faces, material, group)


def line(name, coords, radius, material, group, weights=None):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 12
    data.bevel_depth = radius
    data.bevel_resolution = 3
    data.use_fill_caps = True
    spline = data.splines.new("BEZIER")
    spline.bezier_points.add(len(coords)-1)
    for i, (point, coord) in enumerate(zip(spline.bezier_points, coords)):
        point.co = coord
        point.handle_left_type = point.handle_right_type = "AUTO"
        if weights:
            point.radius = weights[i]
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    data.materials.append(material)
    return obj


def glaze(name, color, roughness):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Coat Weight"].default_value = .26
    return mat


def portrait(piece_name):
    scene_name = f"{piece_name} • Dragon and magic set"
    old = bpy.data.scenes.get(scene_name)
    if old:
        groups = list(old.collection.children_recursive)
        objects = list(old.objects)
        bpy.data.batch_remove(ids=[old, *groups, *objects])
    scene = bpy.data.scenes.new(scene_name)
    bpy.context.window.scene = scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = .01
    scene.unit_settings.length_unit = "MILLIMETERS"
    return scene


def pedestal(piece, source):
    group = collection("01 • Shared 30 mm pedestal", piece)
    for obj in source.objects:
        group.objects.link(obj.copy())


def sculpt(piece, white, pearl):
    body_group = collection("02 • Body and sweeping tail", piece)
    face = collection("03 • Eyes and crown", piece)
    wings = collection("04 • Wings and tail fins", piece)

    masses = [
        oval("Long torso", (0,.25,2.77), (.61,1.04,.61), white, body_group, (0,1,-.19)),
        oval("Shoulder and breast", (0,-.38,2.82), (.64,.54,.69), white, body_group),
        sweep("Upright curved neck", [(0,-.32,2.81),(0,-.51,3.2),(0,-.50,3.86),(0,-.81,4.37)],
              (.54,.53,.34,.39), white, body_group, .92),
        oval("Sloping brow and cheekbones", (0,-.77,4.34), (.65,.68,.51), white, body_group, (0,1,.22)),
        oval("Wedge muzzle", (0,-1.26,4.22), (.43,.48,.27), white, body_group, (0,1,.14)),
        oval("Lower jaw", (0,-1.19,4.09), (.43,.48,.20), white, body_group),
        sweep("First tail sweep", [(0,.85,2.65),(.11,1.3,2.52),(.46,1.65,2.01),(.84,1.76,1.92)],
              (.39,.32,.24,.18), white, body_group),
        sweep("Rising tail tip", [(.73,1.73,1.93),(1.19,1.88,1.83),(1.72,1.52,2.08),(1.87,1.21,2.60)],
              (.19,.15,.10,.032), white, body_group),
    ]
    for side in (-1, 1):
        x = side*.41
        shift = side*.07
        masses.extend([
            sweep("Straight foreleg", [(x,-.49,2.87),(x*1.17,-.55,2.42),
                  (x*1.25,-.60+shift,1.77),(x*1.22,-.70+shift,1.46)],
                  (.28,.24,.15,.16), white, body_group),
            sweep("Bent hind leg", [(x,.75,2.78),(x*1.72,.31,2.38),
                  (x*1.40,.94,1.94),(x*1.22,.69+shift,1.45)],
                  (.38,.33,.22,.17), white, body_group),
        ])
        for label, y in (("Fore", -.80+shift), ("Hind", .60+shift)):
            masses.append(oval(f"{label} paw", (x*1.22,y,1.47), (.24,.32,.22), white, body_group))
            for toe in (-1, 0, 1):
                tx = x*1.22+toe*.13
                ty = y-.19 + abs(toe)*.037
                masses.append(oval("Rounded toe", (tx,ty,1.43), (.093,.153,.10), white, body_group))
                sweep("Polished claw", [(tx,ty-.042,1.47),(tx,ty-.12,1.47),
                      (tx,ty-.16,1.45),(tx,ty-.202,1.385)],
                      (.059,.058,.028,.005), pearl, face, .74)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in masses:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = masses[0]
    bpy.ops.object.join()
    body = bpy.context.object
    body.name = "Continuous sculpt • paws, neck, muzzle and tail"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    body.data.remesh_voxel_size = .021
    bpy.ops.object.voxel_remesh()
    polish = body.modifiers.new("Porcelain rounding", "SMOOTH")
    polish.factor = .9
    polish.iterations = 14
    bpy.ops.object.modifier_apply(modifier=polish.name)
    body.data.materials.clear()
    body.data.materials.append(white)
    for polygon in body.data.polygons:
        polygon.use_smooth = True
    return body, face, wings


def sculpt_face(body, group, white, pearl, iris, pupil):
    for side in (-1, 1):
        def on_head(x, y, z):
            # Cast into the finished sculpt so the face details follow its actual surface.
            origin = Vector((side*x, y, z))
            direction = Vector((-side*.61,.79,0))
            hit, location, normal, _ = body.ray_cast(origin, direction)
            assert hit, origin
            return location, normal

        eye, normal = on_head(.90,-1.51,4.43)
        outer = normal.cross(Vector((0,0,1))).normalized()
        oval("Raised porcelain eye socket", eye-normal*.064, (.252,.092,.211), white, group, normal)
        oval("Glazed iris", eye+normal*.012, (.208,.057,.166), iris, group, normal)
        oval("Dark elliptical pupil", eye+normal*.059, (.112,.019,.128), pupil, group, normal)
        oval("Catchlight", eye+normal*.076+Vector((0,0,.064)) + outer*.033,
             (.030,.014,.029), pearl, group, normal)
        brow = [eye+Vector((side*x,y,z)) for x,y,z in
                [(-.185,-.077,.085),(-.129,-.082,.160),(.026,-.022,.183),(.187,.105,.130)]]
        line("Swept brow ridge", brow, .067, white, group, (.37,.92,1,.22))

        taper = (.19,.16,.107,.008)
        sweep("Swept crown horn", [(side*.42,-.49,4.60),(side*.67,-.33,4.88),
              (side*.91,-.10,5.14),(side*.84,.26,5.39)], taper, white, group, .81)
        sweep("Cheek frill", [(side*.47,-.52,4.26),(side*.68,-.30,4.30),
              (side*.85,-.15,4.39),(side*.94,-.06,4.51)], (.18,.16,.09,.008),
              white, group, .63)
        sweep("Lower cheek spur", [(side*.42,-.45,4.13),(side*.58,-.22,4.12),
              (side*.70,-.08,4.15),(side*.75,.07,4.23)], (.118,.097,.059,.006),
              pearl, group, .63)
        nostril, normal = on_head(.31,-1.87,4.29)
        oval("Nostril recess", nostril-normal*.015, (.053,.020,.029), pearl, group, normal)
        mouth = [on_head(x,y,z)[0] for x,y,z in [
            (.07,-1.85,4.112),(.29,-1.78,4.104),(.53,-1.47,4.073),(.73,-1.19,4.127)
        ]]
        line("Shallow mouth seam", mouth, .021, pearl, group, (.25,.75,1,.21))

    for y,z,r in [(-.23,4.67,.15),(-.13,4.37,.18),(-.035,4.07,.16),(.013,3.81,.14),
                  (.11,3.55,.15),(.39,3.39,.135),(.69,3.27,.11),(.96,3.13,.10),
                  (1.21,2.88,.084), (1.49,2.58,.074), (1.74,2.26,.065)]:
        x = max(0,(y-1.23)*.7)
        sweep("Swept dorsal spine", [(x,y-.11,z-.11),(x,y-.01,z+.08),
              (x,y+.15,z+.15),(x,y+.23,z+.18)], (r,r*.75,r*.46,.008), white, group, .7)


def fan(name, wrist, tips, material, rib, group, billow, scallop, thickness, radii):
    """Stretch scalloped panels between curved spars meeting at the wrist."""
    wrist = Vector(wrist)
    tips = list(map(Vector, tips))
    bend = Vector((0, -billow, abs(billow)*.38))

    def spar(tip, t):
        return cubic(wrist, wrist.lerp(tip,.30)+bend, wrist.lerp(tip,.73)+bend*.52, tip, t)

    for index, (left, right) in enumerate(zip(tips, tips[1:])):
        rows, columns = 24, 18
        inward = (wrist-(left+right)/2).normalized()
        vertices = []
        for i in range(rows+1):
            t = .006 + .994*i/rows
            for j in range(columns+1):
                s = j/columns
                arch = sin(pi*s)
                vertices.append(spar(left,t).lerp(spar(right,t),s)
                                + inward*(scallop*t**2*arch)
                                + bend*(.29*sin(pi*t)*arch))
        width = columns+1
        faces = [(i*width+j, (i+1)*width+j, (i+1)*width+j+1, i*width+j+1)
                 for i in range(rows) for j in range(columns)]
        panel = mesh(f"{name} • scalloped panel {index+1}", vertices, faces, material, group)
        shell = panel.modifiers.new("Porcelain membrane thickness", "SOLIDIFY")
        shell.thickness = thickness
        edge = panel.modifiers.new("Soft membrane edges", "BEVEL")
        edge.width = thickness*.34
        edge.segments = 2

    for index, tip in enumerate(tips):
        weights = radii if index == 0 else tuple(radius*.67 for radius in radii)
        sweep(f"{name} • spar {index+1}",
              [wrist, wrist.lerp(tip,.30)+bend, wrist.lerp(tip,.73)+bend*.52, tip],
              weights, rib, group)


def sculpt_wings(group, white, pearl):
    for side in (-1, 1):
        def p(x,y,z):
            forward = .27*max(0,x-1) if side == -1 else 0
            lift = .075*x if side == -1 else 0
            return (side*x, y-forward, z+lift)
        wrist = p(1.28,.47,5.26)
        sweep("Raised wing arm", [p(.37,-.02,3.20),p(1.12,.08,3.26),p(1.52,.66,4.47),wrist],
              (.24,.23,.12,.107), white, group)
        fan("Raised wing", wrist, [
            p(2.08,1.18,4.72),p(2.12,1.92,3.66),p(1.66,2.04,3.29),
            p(.96,1.77,3.16),p(.43,1.06,3.12),
        ], pearl, white, group, .23, .23, .041, (.113,.099,.067,.023))
        sweep("Wing wrist spur", [wrist,p(1.22,.385,5.38),p(1.25,.29,5.55),p(1.35,.26,5.65)],
              (.092,.089,.043,.005), white, group, .78)

    fan("Forked tail crest", (1.66,1.47,2.15), [
        (1.34,1.50,2.53),(1.63,1.68,3.02),(2.13,1.75,2.80),(2.11,1.20,2.36),
    ], pearl, white, group, .13, .13, .030, (.056,.05,.029,.010))


def cobalt_pattern(body, porcelain, cobalt):
    """Blend the queen's enamel into the porcelain along the dorsal markings."""
    mask = body.data.attributes.new("Dorsal glaze", "FLOAT", "POINT")
    for vertex, value in zip(body.data.vertices, mask.data):
        x,y,z = vertex.co
        contour = .033*sin(15*y+4*z) + .025*sin(24*x-9*z)
        # The front of the neck and chest stays pale as the cobalt wraps around the shoulders.
        crown = z - (4.12 - .17*abs(x) + .08*max(0,-y-1))
        nape = y - (-.43 - .41*abs(x))
        upper = max(crown, nape)
        back = z - (2.67 - .42*max(0,y-.36) + 1.08*max(0,-y-.20))
        socks = 1.72 + .13*sin(y*2+x*3) - z
        lower = max(back, socks)
        neck = min(1,max(0,(z-3.02)/.42))
        neck = neck*neck*(3-2*neck)
        edge = lower*(1-neck) + upper*neck
        mix = min(1,max(0,.5+(edge+contour)/.11))
        value.value = mix*mix*(3-2*mix)

    mat = bpy.data.materials.get("Bishop • cobalt and white glaze")
    if not mat:
        mat = cobalt.copy()
        mat.name = "Bishop • cobalt and white glaze"
        tree = mat.node_tree
        attribute = tree.nodes.new("ShaderNodeAttribute")
        attribute.attribute_name = mask.name
        blend = tree.nodes.new("ShaderNodeMixRGB")
        blend.inputs[1].default_value = porcelain.diffuse_color
        blend.inputs[2].default_value = cobalt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
        tree.links.new(attribute.outputs["Fac"], blend.inputs[0])
        tree.links.new(blend.outputs[0], tree.nodes["Principled BSDF"].inputs["Base Color"])
    return mat


def camera(name, group, location, target, scale):
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = scale
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def studio(scene, queen_scene, slug):
    group = collection("Portrait studio", scene.collection)
    for source in queen_scene.camera.users_collection[0].objects:
        if source.type != "CAMERA":
            group.objects.link(source.copy())
    scene.world = queen_scene.world
    scene.camera = camera("Bishop portrait", group, (7.1,-15,7.4), (0,.30,2.81), 7.15)
    camera("Bishop back and wing inspection", group, (9,13,8.7), (0,.35,2.83), 7.25)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24 if DRAFT else 64
    scene.cycles.adaptive_threshold = .025
    scene.cycles.use_denoising = False
    scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x = 448 if DRAFT else 960
    scene.render.resolution_y = 560 if DRAFT else 1200
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = f"//docs/images/dragon-bishop-{slug}.png"
    if DRAFT:
        scratch = ROOT.parent / "scratch"
        scratch.mkdir(exist_ok=True)
        scene.render.filepath = str(scratch / f"dragon-bishop-{slug}-draft.png")


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SET_FILE))
    queen_scene = bpy.data.scenes["White queen • Dragon and magic set"]
    bpy.context.window.scene = queen_scene
    queen = queen_scene.collection.children["White queen • Elven sorceress"]
    foot = queen.children["01 • Turned pedestal"]

    white_name, white_collection, _ = BISHOPS[0]
    blue_name, blue_collection, _ = BISHOPS[1]
    white_scene = portrait(white_name)
    white_piece = collection(white_collection, white_scene.collection)
    pedestal(white_piece, foot)
    white = glaze("Bishop • snow-white porcelain", (.92,.92,.92), .27)
    pearl = glaze("Bishop • satin white porcelain", (.84,.86,.88), .35)
    pupil = bpy.data.materials["Black violet pupil"]
    amber = glaze("Bishop • amber iris", (.57,.235,.036), .23)
    pale_iris = glaze("Bishop • glacier iris", (.081,.38,.47), .23)
    cobalt = bpy.data.materials["Cobalt enamel"]
    body, head, wings = sculpt(white_piece, white, pearl)
    sculpt_face(body, head, white, pearl, pale_iris, pupil)
    sculpt_wings(wings, white, pearl)
    dorsal = cobalt_pattern(body, white, cobalt)
    studio(white_scene, queen_scene, "porcelain")

    blue_scene = portrait(blue_name)
    blue_piece = collection(blue_collection, blue_scene.collection)
    pedestal(blue_piece, foot)
    blue_materials = {white: cobalt, pale_iris: amber}
    for source in list(white_piece.children)[1:]:
        group = collection(source.name.partition(" • ")[2] + " • cobalt dragon", blue_piece)
        for original in source.objects:
            obj = original.copy()
            group.objects.link(obj)
            slot = obj.material_slots[0]
            material = dorsal if original == body else blue_materials.get(slot.material)
            if material:
                slot.link = "OBJECT"
                slot.material = material
    studio(blue_scene, queen_scene, "cobalt")

    bpy.context.window.scene = white_scene
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = None
    if not DRAFT:
        make_board()
        bpy.context.window.scene = white_scene
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(SET_FILE), compress=True)
    for scene in (white_scene, blue_scene):
        bpy.context.window.scene = scene
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
