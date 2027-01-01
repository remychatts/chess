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
        oval("Long torso", (0,.28,2.82), (.67,1.13,.66), white, body_group, (0,1,-.20)),
        oval("Barrel chest", (0,-.35,2.96), (.77,.71,.84), white, body_group),
        sweep("Arched neck", [(0,-.37,3.01),(0,-.74,3.56),(0,-.54,4.14),(0,-.81,4.78)],
              (.71,.59,.47,.55), white, body_group, .99),
        oval("Broad crown", (0,-.83,4.78), (.80,.77,.56), white, body_group, (0,1,.13)),
        oval("Short muzzle", (0,-1.29,4.62), (.59,.52,.30), white, body_group),
        oval("Chin", (0,-1.21,4.48), (.56,.51,.23), white, body_group),
        sweep("First tail sweep", [(0,.86,2.66),(.12,1.41,2.47),(.45,1.66,2.02),(.84,1.76,1.92)],
              (.47,.38,.26,.18), white, body_group),
        sweep("Rising tail tip", [(.73,1.73,1.95),(1.22,1.89,1.76),(1.66,1.38,2.04),(1.99,.86,2.67)],
              (.20,.16,.093,.018), white, body_group),
    ]
    for side in (-1, 1):
        x = side*.54
        shift = side*.065
        masses.extend([
            oval("Cheek", (x*.77,-1.08,4.61), (.36,.50,.30), white, body_group),
            sweep("Brow arch", [(side*.16,-1.55,4.91),(side*.35,-1.55,5.09),
                  (side*.61,-1.37,5.14),(side*.72,-1.01,4.99)],
                  (.06,.14,.15,.08), white, body_group),
            oval("Deltoid", (x,-.38,2.90), (.35,.46,.60), white, body_group, (0,1,.31)),
            sweep("Braced foreleg", [(x,-.46,2.96),(x*1.18,-.44,2.40),
                  (x*1.13,-.66+shift,1.82),(x*1.10,-.71+shift,1.46)],
                  (.33,.315,.17,.19), white, body_group),
            oval("Haunch", (x,.72,2.57), (.39,.50,.56), white, body_group, (0,1,.56)),
            sweep("Hock", [(x,.55,2.59),(x*1.53,.49,2.25),
                  (x*1.21,1.16,2.07),(x*1.10,.79+shift,1.45)],
                  (.39,.34,.205,.18), white, body_group),
        ])
        for label, y in (("Fore", -.80+shift), ("Hind", .71+shift)):
            masses.append(oval(f"{label} paw", (x*1.10,y,1.47), (.27,.34,.23), white, body_group))
            for toe in (-1, 0, 1):
                tx = x*1.10+toe*.15
                ty = y-.19 + abs(toe)*.037
                masses.append(oval("Rounded toe", (tx,ty,1.43), (.103,.163,.108), white, body_group))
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

        eye, _ = on_head(.56,-1.73,4.81)
        normal = Vector((side*.48,-.87,.09)).normalized()
        outward = Vector((side*.87,.48,0))
        center = eye + normal*.010
        oval("Eye rim", center, (.278,.114,.218), pupil, group, normal)
        oval("Glazed iris", center+normal*.018, (.254,.114,.206), iris, group, normal)
        gaze = center+normal*.106-outward*.005
        oval("Dark elliptical pupil", gaze, (.146,.046,.182), pupil, group, normal)
        oval("Catchlight", gaze+normal*.039-outward*(side*.046)+Vector((0,0,.066)),
             (.031,.016,.031), pearl, group, normal)
        brow = [eye+outward*x+normal*y+Vector((0,0,z)) for x,y,z in [
            (-.27,-.01,.020),(-.16,.094,.138),(.052,.07,.221),(.26,-.07,.15),(.33,-.15,.08)]]
        line("Swept upper lid", brow, .062, white, group, (.28,.81,1,.80,.15))

        sweep("Swept crown fin", [(side*.48,-.66,5.03),(side*.65,-.52,5.32),
              (side*.80,-.34,5.49),(side*.88,-.12,5.80)], (.255,.27,.135,.007),
              white, group, .68)
        sweep("Cheek frill", [(side*.60,-.64,4.76),(side*.83,-.46,4.76),
              (side*.91,-.23,4.84),(side*.99,-.13,4.94)], (.17,.155,.09,.006),
              white, group, .65)
        sweep("Lower cheek spur", [(side*.55,-.58,4.55),(side*.72,-.38,4.53),
              (side*.83,-.21,4.54),(side*.91,-.11,4.59)], (.134,.119,.07,.004),
              white, group, .65)
        nostril, normal = on_head(.26,-1.90,4.64)
        oval("Nostril recess", nostril-normal*.009, (.047,.018,.024), pupil, group, normal)
        mouth = [on_head(x,y,4.455+.090*x**4)[0] for x,y in [
            (.077,-1.86),(.24,-1.86),(.45,-1.76),(.64,-1.61),(.78,-1.40),(.87,-1.16)
        ]]
        line("Mouth seam", mouth, .009, pupil, group, (1,1,1,1,.85,.1))

    for y,z,r in [(-.60,5.25,.15),(-.29,5.10,.16),(-.11,4.81,.18),(-.10,4.52,.17),
                  (-.08,4.23,.16),(-.02,3.95,.16),(.10,3.68,.15),(.32,3.49,.14),
                  (.60,3.37,.135),(.88,3.21,.12),(1.10,3.03,.105),(1.28,2.82,.094),
                  (1.44,2.60,.086),(1.61,2.38,.079),(1.72,2.22,.067)]:
        x = max(0,(y-1.23)*.96)
        sweep("Swept dorsal spine", [(x,y-.11,z-.11),(x,y-.01,z+.08),
              (x,y+.18,z+.16),(x,y+.29,z+.21)], (r,r*.75,r*.46,.008), white, group, .7)


def fan(name, wrist, tips, material, rib, group, bend, scallop, thickness, radii):
    """Stretch scalloped panels between curved spars meeting at the wrist."""
    wrist = Vector(wrist)
    tips = list(map(Vector, tips))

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
                                + bend*(.105*sin(pi*t)*arch))
        width = columns+1
        faces = [(i*width+j, (i+1)*width+j, (i+1)*width+j+1, i*width+j+1)
                 for i in range(rows) for j in range(columns)]
        panel = mesh(f"{name} • scalloped panel {index+1}", vertices, faces, material, group)
        shell = panel.modifiers.new("Porcelain membrane thickness", "SOLIDIFY")
        shell.thickness = thickness
        shell.offset = 0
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
            # Bring the far wing forward so its scalloped edge clears the face.
            reach = max(0, x-1.28) if side < 0 else 0
            return (side*x, y-.94*reach, z+.08*reach)

        wrist = p(1.28,-.09,5.08)
        sweep("Wing arm", [p(.40,-.06,3.38),p(.91,-.11,3.76),p(1.42,.54,3.55),p(1.41,.61,3.94)],
              (.27,.23,.15,.135), white, group)
        sweep("Wing forearm", [p(1.41,.61,3.88),p(1.42,.59,4.29),p(1.16,-.10,4.90),wrist],
              (.14,.14,.12,.113), white, group)
        fan("Mantled wing", wrist, [
            p(2.21,2.14,3.21),p(1.94,1.84,3.07),p(1.51,1.72,3.06),
            p(1.04,1.53,3.10),p(.68,1.24,3.02),p(.39,.52,3.26),
        ], pearl, white, group, Vector((side*.26,.20,.49)), .29, .022, (.114,.098,.061,.013))

    fan("Tail fin", (1.42,1.56,1.99), [
        (1.49,1.58,2.56),(1.82,1.21,2.74),(2.15,.71,2.94),
        (2.19,.85,2.51),(2.16,1.05,2.18),(1.99,1.18,1.96),
    ], pearl, white, group, Vector((0,-.12,.04)), .145, .017, (.056,.05,.029,.010))


def cobalt_pattern(body, porcelain, cobalt):
    """Blend the queen's enamel into the porcelain along the dorsal markings."""
    mask = body.data.attributes.new("Dorsal glaze", "FLOAT", "POINT")
    for vertex, value in zip(body.data.vertices, mask.data):
        x,y,z = vertex.co
        contour = .033*sin(15*y+4*z) + .025*sin(24*x-9*z)
        # The front of the neck and chest stays pale as the cobalt wraps around the shoulders.
        crown = z - (4.36 - .17*abs(x) + .08*max(0,-y-1))
        nape = y - (-.50 - .64*abs(x))
        upper = max(crown, nape)
        back = z - (2.67 - .42*max(0,y-.36) + 1.08*max(0,-y-.20))
        socks = 1.72 + .13*sin(y*2+x*3) - z
        tail = min(x-.77, z-1.95+.21*(x-1.1))
        lower = max(back, socks, tail)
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
    scene.camera = camera("Bishop portrait", group, (4,-15,6.4), (0,.30,2.81), 7.15)
    camera("Bishop back and wing inspection", group, (9,13,8.7), (0,.54,2.83), 7.65)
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
