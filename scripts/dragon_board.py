"""Build the Dragon and Magic board from the available piece portraits.

From the repository root:
    blender -b dragon-magic-chess.blend -P scripts/dragon_board.py
Pass -- --draft for a smaller preview without saving the set.
"""

import sys
from math import radians
from pathlib import Path
from string import ascii_lowercase

import bpy
from mathutils import Vector

BOARD_SCENE = 'Board • Dragon and magic set'
PIECES = {
    'Pawn': ('White pawn • Bunny', [f'{file}2' for file in 'abcdefgh'], 180),
    'Rook': ('White rook • Archer', ['a1', 'h1'], 90),
    'Knight': ('White knight • Snake elf enchantress', ['b1', 'g1'], 180),
    'Queen': ('White queen • Elven sorceress', ['d1'], 180),
    'King': ('White king • Poseidon', ['e1'], 180),
}
BISHOPS = (
    ('White bishop · Porcelain dragon', 'White bishop • Porcelain dragon', 'c1'),
    ('White bishop · Cobalt dragon', 'White bishop • Cobalt dragon', 'f1'),
)
SQUARE = 4.5  # 45 mm, matching the Percy Jackson tabletop board


def refresh_board_piece(scene, piece):
    """Rebind board instances when a portrait generator replaces a collection."""
    board = bpy.data.scenes.get(BOARD_SCENE)
    if board:
        for obj in board.objects:
            if obj.get('portrait_scene') == scene.name:
                obj.instance_collection = piece


def make_board():
    previous = bpy.data.scenes.get(BOARD_SCENE)
    if previous:
        for collection in list(previous.collection.children):
            for obj in list(collection.objects):
                bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.collections.remove(collection)
        bpy.data.scenes.remove(previous)

    scene = bpy.data.scenes.new(BOARD_SCENE)
    bpy.context.window.scene = scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = .01
    scene.unit_settings.length_unit = 'MILLIMETERS'

    def group(name):
        collection = bpy.data.collections.new(name)
        scene.collection.children.link(collection)
        return collection

    board = group('01 • Porcelain and enamel board')
    lineup = group('02 • White pieces')
    studio = group('03 • Board studio')

    def add_object(name, data, location, collection):
        obj = bpy.data.objects.new(name, data)
        collection.objects.link(obj)
        obj.location = location
        return obj

    def box(name, location, size, finish, bevel, collection=board):
        bpy.ops.mesh.primitive_cube_add(size=1, location=location, scale=size)
        obj = bpy.context.object
        obj.name = name
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        scene.collection.objects.unlink(obj)
        collection.objects.link(obj)
        obj.data.materials.append(finish)
        if bevel:
            corners = obj.modifiers.new('Soft edges', 'BEVEL')
            corners.width = bevel
            corners.segments = 3
            corners.harden_normals = True
            obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')

    def glaze(name, color, roughness):
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mat.diffuse_color = (*color, 1)
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = mat.diffuse_color
        shader.inputs['Roughness'].default_value = roughness
        shader.inputs['Coat Weight'].default_value = .20
        return mat

    ivory = bpy.data.materials['Glazed ivory porcelain']
    gold = bpy.data.materials['Polished antique gold']
    cobalt = bpy.data.materials['Cobalt enamel']
    midnight = bpy.data.materials['Midnight blue lining']
    blue_tile = glaze('Board • blue porcelain', (.064, .131, .245), .32)
    floor = glaze('Board • warm gray sweep', (.325, .309, .29), .68)

    box('Midnight plinth', (0, 0, -.87), (39.9, 39.9, .79), midnight, .17)
    box('Gilt plinth inlay', (0, 0, -.64), (39.95, 39.95, .077), gold, .025)
    box('Cobalt frame', (0, 0, -.375), (39.5, 39.5, .64), cobalt, .14)
    box('Gilt edging around the tiles', (0, 0, -.105), (36.25, 36.25, .18), gold, .07)

    for rank in range(8):
        for file in range(8):
            center = ((file-3.5)*SQUARE, (rank-3.5)*SQUARE, -.082)
            finish = blue_tile if (file + rank) % 2 == 0 else ivory
            box(f'{ascii_lowercase[file]}{rank+1} tile', center,
                (SQUARE-.025, SQUARE-.025, .164), finish, .025)

    for index in range(8):
        center = (index-3.5)*SQUARE
        for label, x, y in ((ascii_lowercase[index], center, -18.91),
                            (str(index+1), -18.91, center)):
            text = bpy.data.curves.new(f'Coordinate {label}', 'FONT')
            text.body = label
            text.size = .66
            text.align_x = text.align_y = 'CENTER'
            text.materials.append(gold)
            add_object(text.name, text, (x, y, -.051), board)

    portraits = [(f'White {role.lower()}', collection, squares, turn)
                 for role, (collection, squares, turn) in PIECES.items()]
    portraits.extend((name, collection, [square], 180)
                     for name, collection, square in BISHOPS
                     if bpy.data.scenes.get(f'{name} • Dragon and magic set'))
    for name, collection_name, squares, turn in portraits:
        portrait = bpy.data.scenes[f'{name} • Dragon and magic set']
        piece = portrait.collection.children[collection_name]
        for square in squares:
            x = (ascii_lowercase.index(square[0])-3.5)*SQUARE
            y = (int(square[1])-4.5)*SQUARE
            obj = add_object(f'{square} • {name}', None, (x, y, 0), lineup)
            obj.rotation_euler.z = radians(turn)
            obj.instance_type = 'COLLECTION'
            obj.instance_collection = piece
            obj['portrait_scene'] = portrait.name

    def aim(obj, target):
        obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()

    box('Studio floor', (0, 0, -1.77), (250, 250, 1), floor, 0, studio)
    scene.world = bpy.data.scenes['White queen • Dragon and magic set'].world
    for name, location, target, energy, size, color in [
        ('Warm key', (22, 17, 38), (0, -6, 0), 22500, 25, (1, .91, .80)),
        ('Cool fill', (-24, 3, 25), (0, -9, 0), 10500, 22, (.78, .87, 1)),
        ('Soft backlight', (8, -31, 34), (0, -4, 0), 18500, 26, (1, .91, .82)),
    ]:
        light = bpy.data.lights.new(name, 'AREA')
        light.energy = energy
        light.shape = 'DISK'
        light.size = size
        light.color = color
        aim(add_object(name, light, location, studio), target)

    camera = bpy.data.cameras.new('Dragon and magic board camera')
    camera.type = 'ORTHO'
    camera.ortho_scale = 61
    scene.camera = add_object('Board camera • Black side', camera, (27, 64, 51), studio)
    aim(scene.camera, (0, -1.5, 1.5))
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                view = area.spaces.active
                view.overlay.show_overlays = False
                view.shading.color_type = 'MATERIAL'
                view.region_3d.view_perspective = 'CAMERA'
                view.region_3d.view_camera_zoom = 0

    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 32
    scene.cycles.adaptive_min_samples = 6
    scene.cycles.adaptive_threshold = .045
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.use_denoising = False
    scene.view_settings.view_transform = 'AgX'
    scene.render.resolution_x = 2160
    scene.render.resolution_y = 1620
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.filepath = '//docs/images/dragon-board.png'
    return scene


if __name__ == '__main__':
    root = Path(__file__).resolve().parent.parent
    set_file = root / 'dragon-magic-chess.blend'
    if Path(bpy.data.filepath) != set_file:
        bpy.ops.wm.open_mainfile(filepath=str(set_file))
    scene = make_board()
    if '--' in sys.argv and '--draft' in sys.argv[sys.argv.index('--') + 1:]:
        scratch = root.parent / 'scratch'
        scratch.mkdir(exist_ok=True)
        scene.render.resolution_percentage = 25
        scene.cycles.samples = 16
        scene.render.filepath = str(scratch / 'dragon-board-draft.png')
    else:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(set_file), compress=True)
    bpy.ops.render.render(write_still=True)
