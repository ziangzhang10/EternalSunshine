import math
import os

import bpy
from mathutils import Vector


ROOT = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.path.join(ROOT, "schloss_sanssouci.blend")
PREVIEW_PATH = os.path.join(ROOT, "schloss_sanssouci_preview.png")
PLAN_PATH = os.path.join(ROOT, "schloss_sanssouci_floorplan.png")

GROUPS = {}
CURRENT_GROUP = "Palace"


def group(name):
    global CURRENT_GROUP
    CURRENT_GROUP = name
    if name not in GROUPS:
        collection = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(collection)
        GROUPS[name] = collection


def register(obj):
    collection = GROUPS[CURRENT_GROUP]
    for existing in list(obj.users_collection):
        existing.objects.unlink(obj)
    collection.objects.link(obj)
    return obj


def color(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1.0,)


def make_material(name, hex_color, roughness=0.75):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = color(hex_color)
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = color(hex_color)
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = roughness
    return mat


def box(name, location, dimensions, mat, rotation=0.0, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    obj.rotation_euler[2] = rotation
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel:
        modifier = obj.modifiers.new("Soft masonry edges", "BEVEL")
        modifier.width = bevel
        modifier.segments = 2
        obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return register(obj)


def cylinder(name, location, radius, depth, mat, vertices=24, rotation=0.0):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices,
        radius=radius,
        depth=depth,
        location=location,
        rotation=(0, 0, rotation),
    )
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return register(obj)


def sphere(name, location, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=20, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return register(obj)


def mesh_object(name, vertices, faces, mat):
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    GROUPS[CURRENT_GROUP].objects.link(obj)
    return obj


def roof_slab(name, center, size, z, mat):
    obj = box(name, (center[0], center[1], z), (size[0], size[1], 0.55), mat)
    obj["hide_for_floorplan"] = True
    return obj


def curved_wall(name, center_y, radius_x, radius_y, start, end, segments, z0, z1, mat):
    vertices = []
    faces = []
    for index in range(segments + 1):
        angle = start + (end - start) * index / segments
        x = radius_x * math.cos(angle)
        y = center_y - radius_y * math.sin(angle)
        vertices.extend([
            (x, y, z0),
            (x, y, z1),
            (x * 0.96, y + 0.04, z0),
            (x * 0.96, y + 0.04, z1),
        ])
    for index in range(segments):
        first = index * 4
        second = first + 4
        faces.extend([
            (first, second, second + 1, first + 1),
            (first + 2, first + 3, second + 3, second + 2),
            (first + 1, second + 1, second + 3, first + 3),
            (first + 2, second + 2, second, first),
        ])
    faces.extend([
        (0, 1, 3, 2),
        (segments * 4, segments * 4 + 2, segments * 4 + 3, segments * 4 + 1),
    ])
    return mesh_object(name, vertices, faces, mat)


def add_text(name, body, location, size, mat):
    curve = bpy.data.curves.new(name + "Curve", "FONT")
    curve.body = body
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.size = size
    obj = bpy.data.objects.new(name, curve)
    GROUPS[CURRENT_GROUP].objects.link(obj)
    obj.location = location
    obj.data.materials.append(mat)
    return obj


def add_room(name, center, dimensions, floor_mat, label_mat, label_size=1.0):
    x, y = center
    width, depth = dimensions
    box(name + " floor", (x, y, 0.035), (width, depth, 0.07), floor_mat)
    label = add_text(name + " label", name, (x, y, 0.09), label_size, label_mat)
    label["floorplan_annotation"] = True


def add_window(name, x, y, width, sill, height, rotation, mats, south=True):
    side = -1 if south else 1
    box(name + " glazing", (x, y, sill + height / 2), (width, 0.16, height), mats["glass"], rotation)
    for sign in (-1, 1):
        dx = math.cos(rotation) * sign * width * 0.46
        dy = math.sin(rotation) * sign * width * 0.46
        box(name + " jamb", (x + dx, y + dy, sill + height / 2),
            (0.18, 0.27, height + 0.28), mats["stone"], rotation)
    box(name + " sill", (x, y + side * 0.08, sill - 0.07),
        (width + 0.35, 0.42, 0.18), mats["stone"], rotation)
    box(name + " lintel", (x, y, sill + height + 0.12),
        (width + 0.35, 0.38, 0.24), mats["stone"], rotation)


def build_main_palace(mats):
    group("Palace shell")
    half_length = 39.0
    half_depth = 7.5
    wall_height = 5.8
    bay_width = 5.2
    zmid = wall_height / 2

    box("Main palace floor plate", (0, 0, -0.25), (78, 15, 0.25), mats["floor"])
    box("South facade base course", (0, -half_depth, 0.55), (78, 0.72, 0.8), mats["stone"])
    box("North facade base course", (0, half_depth, 0.55), (78, 0.72, 0.8), mats["stone"])

    # Fifteen bays on each long elevation; the center bay group meets the oval hall.
    for index in range(15):
        x = (index - 7) * bay_width
        for south in (True, False):
            y = -half_depth if south else half_depth
            facade = "Garden" if south else "Court"
            is_center = south and abs(x) < 10
            if not is_center:
                box(f"{facade} bay {index + 1} lower wall", (x, y, 0.78),
                    (bay_width - 0.18, 0.55, 1.15), mats["wall"])
                box(f"{facade} bay {index + 1} upper wall", (x, y, 5.08),
                    (bay_width - 0.18, 0.55, 1.44), mats["wall"])
                glass_width = 3.15 if south else 2.25
                glass_height = 3.55 if south else 2.9
                add_window(f"{facade} bay {index + 1}", x, y,
                           glass_width, 1.36, glass_height, 0, mats, south)
            box(f"{facade} pilaster {index + 1}", (x + bay_width / 2 - 0.18, y, 3.0),
                (0.36, 0.68, 4.25), mats["wall_trim"])

    # Main pavilion's elliptical garden projection and the large Marble Hall.
    group("Oval Marble Hall")
    oval_x = 10.1
    oval_y = 6.2
    oval_center_y = -1.0
    box("Marble Hall floor", (0, oval_center_y, -0.02), (18.8, 11.2, 0.08), mats["hall_floor"], bevel=0.25)
    west_south_wall = curved_wall(
        "Marble Hall west and south enclosure", oval_center_y, oval_x, oval_y,
        0, 1.5 * math.pi - 0.20, 36, 0.08, 5.35, mats["wall"],
    )
    east_south_wall = curved_wall(
        "Marble Hall east and south enclosure", oval_center_y, oval_x, oval_y,
        1.5 * math.pi + 0.20, 2 * math.pi, 12, 0.08, 5.35, mats["wall"],
    )
    west_south_wall["hide_for_floorplan"] = True
    east_south_wall["hide_for_floorplan"] = True
    # Recessed windows follow the garden-facing half of the ellipse.
    for index in range(9):
        angle = math.pi * (index + 0.5) / 9
        x = oval_x * math.cos(angle)
        y = oval_center_y - oval_y * math.sin(angle)
        tangent = math.atan2(-oval_y * math.cos(angle), -oval_x * math.sin(angle))
        width = 3.0
        glazing = box(f"Marble Hall window {index + 1} glazing", (x, y, 3.0),
                      (width, 0.15, 3.65), mats["glass"], tangent)
        glazing["hide_for_floorplan"] = True
        sill = box(f"Marble Hall window {index + 1} sill", (x, y - 0.12, 1.16),
                   (width + 0.4, 0.42, 0.18), mats["stone"], tangent)
        sill["hide_for_floorplan"] = True
    for angle in [math.pi * i / 9 for i in range(1, 9)]:
        x = oval_x * math.cos(angle)
        y = oval_center_y - oval_y * math.sin(angle)
        tangent = math.atan2(-oval_y * math.cos(angle), -oval_x * math.sin(angle))
        pier = cylinder("Marble Hall exterior pier", (x, y, 2.8), 0.32, 5.45, mats["wall_trim"], 16, tangent)
        pier["hide_for_floorplan"] = True

    # North vestibule, guest apartments, east royal apartment and service strip.
    group("Interior floor plan")
    add_room("01 Vestibule", (0, 5.15), (10.2, 4.3), mats["floor_room"], mats["label"], 1.05)
    add_room("02 Marble Hall", (0, -1.1), (12.6, 8.1), mats["floor_hall"], mats["label"], 1.15)
    guest_names = [
        "08 Guest Room",
        "09 Guest Room",
        "10 Guest Room",
        "11 Voltaire Room",
        "12 Rothenburg Room",
    ]
    guest_centers = [-33, -27, -21, -15, -9]
    for index, (name, x) in enumerate(zip(guest_names, guest_centers)):
        add_room(name, (x, -1.2), (5.8, 10.8), mats["floor_room"], mats["label"], 0.62)
        if index:
            box("Guest partition " + str(index), (x + 3.0, -1.2, 2.15),
                (0.22, 10.4, 4.3), mats["partition"])
    add_room("07 Small Gallery", (-22.0, 5.3), (25.5, 3.0), mats["floor_gallery"], mats["label"], 0.86)
    for name, x in [
        ("03 Audience and Dining", 10.5),
        ("04 Concert Room", 17.5),
        ("05 Study and Bedroom", 24.5),
    ]:
        add_room(name, (x, -1.2), (6.6, 10.8), mats["floor_room"], mats["label"], 0.68)
    add_room("06 Library", (33.0, -1.2), (7.5, 10.8), mats["floor_gallery"], mats["label"], 0.9)
    add_room("13 Service Rooms", (44.0, 18.5), (10.5, 20.0), mats["floor_service"], mats["label"], 0.95)
    add_room("13 Service Rooms", (-44.0, 18.5), (10.5, 20.0), mats["floor_service"], mats["label"], 0.95)

    # Main room separations, with small breaks for doors.
    group("Interior partitions")
    for x in (-30.0, -24.0, -18.0, -12.0, 13.8, 21.0, 28.0):
        box("Room partition", (x, -1.0, 2.3), (0.18, 9.2, 4.6), mats["partition"])
    box("Gallery front partition west", (-22, 3.65, 2.3), (25.5, 0.18, 4.6), mats["partition"])
    box("Service partition", (22, 3.65, 2.3), (21.5, 0.18, 4.6), mats["partition"])
    box("Vestibule west partition", (-5.35, 5.0, 2.3), (0.18, 4.0, 4.6), mats["partition"])
    box("Vestibule east partition", (5.35, 5.0, 2.3), (0.18, 4.0, 4.6), mats["partition"])

    group("Palace shell")
    # End walls and north/south perimeter returns.
    for x in (-39.0, 39.0):
        box("End wall", (x, 0, zmid), (0.58, 15, wall_height), mats["wall"])
    box("North cornice", (0, 7.55, 5.75), (79, 0.95, 0.55), mats["wall_trim"])
    box("South cornice west", (-24.5, -7.55, 5.75), (29, 0.95, 0.55), mats["wall_trim"])
    box("South cornice east", (24.5, -7.55, 5.75), (29, 0.95, 0.55), mats["wall_trim"])

    roof_slab("Main low roof", (0, 0), (78.5, 15.6), 6.15, mats["roof"])
    roof_slab("Central pavilion roof", (0, -1.0), (20.2, 12.5), 6.4, mats["roof"])
    dome_drum = cylinder("Dome drum", (0, -1.0, 7.0), 6.5, 1.35, mats["wall_trim"], 48)
    dome_drum["hide_for_floorplan"] = True
    dome = sphere("Shallow central dome", (0, -1.0, 7.55), (6.5, 6.5, 3.0), mats["roof_dome"])
    dome["hide_for_floorplan"] = True
    lantern_base = cylinder("Dome lantern base", (0, -1.0, 10.2), 1.15, 0.55, mats["wall_trim"], 24)
    lantern_base["hide_for_floorplan"] = True
    lantern_cap = sphere("Dome lantern cap", (0, -1.0, 10.65), (0.85, 0.85, 0.65), mats["roof_dome"])
    lantern_cap["hide_for_floorplan"] = True
    roof_slab("Roof balustrade base", (0, 0), (78.5, 0.35), 6.65, mats["wall_trim"])
    for index in range(31):
        x = -37.5 + index * 2.5
        cylinder("Roof baluster south " + str(index), (x, -7.7, 7.05), 0.11, 0.8, mats["wall_trim"], 12)
        cylinder("Roof baluster north " + str(index), (x, 7.7, 7.05), 0.11, 0.8, mats["wall_trim"], 12)


def build_service_wings(mats):
    group("Later service wings")
    for side, x in (("West", -44.0), ("East", 44.0)):
        box(side + " service wing floor", (x, 18.5, -0.25), (12.0, 22.0, 0.25), mats["floor"])
        mass = box(side + " service wing mass", (x, 18.5, 3.25), (12.0, 22.0, 6.5), mats["wall"])
        mass["hide_for_floorplan"] = True
        for y in (10.0, 15.0, 22.0, 27.0):
            for z in (2.1, 5.1):
                window = box(f"{side} wing window", (x, y, z), (2.3, 0.16, 1.6), mats["glass"])
                window["hide_for_floorplan"] = True
        roof_slab(side + " service wing roof", (x, 18.5), (12.5, 22.5), 6.7, mats["roof"])


def build_colonnade(mats):
    group("North semicircular colonnade")
    radius = 37.5
    center_y = 7.5
    count = 33
    points = []
    for index in range(count):
        angle = math.pi * index / (count - 1)
        x = radius * math.cos(angle)
        y = center_y + radius * math.sin(angle)
        points.append((x, y))
        cylinder(f"Court colonnade column {index + 1}", (x, y, 2.15),
                 0.48, 4.3, mats["wall_trim"], 24)
        cylinder(f"Court colonnade base {index + 1}", (x, y, 0.22),
                 0.68, 0.35, mats["stone"], 24)
        cylinder(f"Court colonnade capital {index + 1}", (x, y, 4.25),
                 0.67, 0.35, mats["wall_trim"], 24)
    for index in range(count - 1):
        x1, y1 = points[index]
        x2, y2 = points[index + 1]
        dx, dy = x2 - x1, y2 - y1
        length = math.sqrt(dx * dx + dy * dy)
        angle = math.atan2(dy, dx)
        box(f"Colonnade entablature {index + 1}",
            ((x1 + x2) / 2, (y1 + y2) / 2, 4.45),
            (length + 0.3, 0.62, 0.48), mats["wall_trim"], angle)


def setup_scene(mats):
    group("Site")
    box("Ground plane", (0, 14, -0.65), (150, 125, 0.7), mats["ground"])
    box("Garden terrace apron", (0, -21, -0.12), (104, 24, 0.24), mats["stone"])
    box("Forecourt paving", (0, 25, -0.10), (75, 38, 0.24), mats["court"])

    group("Cameras and lighting")
    bpy.ops.object.camera_add(location=(-92, -108, 72))
    camera = bpy.context.object
    camera.name = "Garden facade camera"
    camera.location = (-92, -126, 46)
    direction = Vector((0, 2, 4.2)) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 126
    register(camera)

    bpy.ops.object.camera_add(location=(0, 10, 145))
    plan_camera = bpy.context.object
    plan_camera.name = "Top-down floor plan camera"
    plan_camera.rotation_euler = (0, 0, 0)
    plan_camera.data.type = "ORTHO"
    plan_camera.data.ortho_scale = 132
    register(plan_camera)

    bpy.ops.object.light_add(type="SUN", location=(-45, -55, 70))
    sun = bpy.context.object
    sun.name = "Soft afternoon sun"
    sun.rotation_euler = (math.radians(24), math.radians(-28), math.radians(-28))
    sun.data.energy = 1.2
    sun.data.angle = math.radians(12)
    register(sun)

    bpy.ops.object.light_add(type="AREA", location=(0, -35, 38))
    fill = bpy.context.object
    fill.name = "Garden facade fill"
    fill.data.energy = 1200
    fill.data.shape = "DISK"
    fill.data.size = 50
    register(fill)

    world = bpy.data.worlds.new("Potsdam daylight")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.69, 0.78, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.45
    bpy.context.scene.world = world
    return camera, plan_camera


def render_views(camera, plan_camera):
    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1300
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass

    engine = scene.render.engine
    scene.camera = camera
    scene.render.filepath = PREVIEW_PATH
    annotations = [obj for obj in bpy.data.objects if obj.get("floorplan_annotation")]
    for obj in annotations:
        obj.hide_render = True
    bpy.ops.render.render(write_still=True)

    roofs = [obj for obj in bpy.data.objects if obj.get("hide_for_floorplan")]
    for obj in roofs:
        obj.hide_render = True
    for obj in annotations:
        obj.hide_render = False
    for obj in GROUPS["Interior partitions"].objects:
        obj.hide_render = True
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1200
    scene.display.shading.light = "FLAT"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.background_type = "WORLD"
    scene.display.shading.show_shadows = False
    scene.display.shading.show_cavity = False
    scene.camera = plan_camera
    scene.render.filepath = PLAN_PATH
    bpy.ops.render.render(write_still=True)

    for obj in roofs:
        obj.hide_render = False
    for obj in annotations:
        obj.hide_render = True
    for obj in GROUPS["Interior partitions"].objects:
        obj.hide_render = False
    scene.render.engine = engine
    scene.camera = camera
    scene.render.filepath = PREVIEW_PATH
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)


def build():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in list(bpy.data.collections):
        if collection.name != "Collection":
            bpy.data.collections.remove(collection)

    mats = {
        "wall": make_material("Warm Potsdam yellow", "#D5B46E"),
        "wall_trim": make_material("Limestone trim", "#E6D5A9"),
        "stone": make_material("Sandstone", "#A99570"),
        "glass": make_material("Muted blue grey glazing", "#71929A", 0.28),
        "floor": make_material("Interior base", "#C7BFAE"),
        "floor_room": make_material("Room floor", "#B6A789"),
        "floor_hall": make_material("Marble Hall floor", "#A99A7D"),
        "floor_gallery": make_material("Gallery floor", "#A6BDB5"),
        "floor_service": make_material("Service-room floor", "#B39C78"),
        "partition": make_material("Interior partitions", "#EEE7D7"),
        "roof": make_material("Lead grey roof", "#64717A"),
        "roof_dome": make_material("Copper dome", "#697B70"),
        "ground": make_material("Park lawn", "#83966A"),
        "court": make_material("Forecourt gravel", "#C6BDA8"),
        "hall_floor": make_material("Marble Hall plan", "#D4C7A9"),
        "label": make_material("Floor plan labels", "#161411"),
    }

    build_main_palace(mats)
    build_service_wings(mats)
    build_colonnade(mats)
    camera, plan_camera = setup_scene(mats)

    # Add a scale and north indicator to the roof-free plan view.
    group("Plan annotations")
    add_text("Orientation north", "N", (0, 54, 0.1), 2.2, mats["label"])["floorplan_annotation"] = True
    box("North arrow stem", (0, 51.5, 0.10), (0.22, 3.0, 0.14), mats["label"])
    box("North arrow head", (0, 53.0, 0.10), (1.0, 0.22, 0.14), mats["label"])
    render_views(camera, plan_camera)


if __name__ == "__main__":
    build()
