import bpy
import math
import os
from mathutils import Vector


ROOT = os.path.dirname(os.path.abspath(__file__))
OUTPUT_BLEND = os.path.join(ROOT, "buendia_mansion.blend")
OUTPUT_RENDER = os.path.join(ROOT, "buendia_mansion_preview.png")


def hex_color(hex_value):
    value = hex_value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1.0,)


def material(name, color, roughness=0.55, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = color
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def box(name, location, scale, mat=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        obj.data.materials.append(mat)
    if bevel > 0:
        modifier = obj.modifiers.new(name="Soft edges", type="BEVEL")
        modifier.width = bevel
        modifier.segments = 2
        obj.modifiers.new(name="Weighted normals", type="WEIGHTED_NORMAL")
    return obj


def cylinder(name, location, radius, depth, mat=None, vertices=24):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices,
        radius=radius,
        depth=depth,
        location=location,
    )
    obj = bpy.context.object
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    obj.modifiers.new(name="Weighted normals", type="WEIGHTED_NORMAL")
    return obj


def gable_roof(name, center_x, center_y, width, depth, wall_z, roof_height, mat):
    x0 = center_x - width / 2
    x1 = center_x + width / 2
    y0 = center_y - depth / 2
    y1 = center_y + depth / 2
    z0 = wall_z
    z1 = wall_z + roof_height
    verts = [
        (x0, y0, z0), (x1, y0, z0),
        (x1, y1, z0), (x0, y1, z0),
        (center_x, y0, z1), (center_x, y1, z1),
    ]
    faces = [
        (0, 1, 4),
        (3, 5, 2),
        (0, 4, 5, 3),
        (1, 2, 5, 4),
        (0, 3, 2, 1),
    ]
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    bevel = obj.modifiers.new(name="Roof edges", type="BEVEL")
    bevel.width = 0.08
    bevel.segments = 2
    obj.modifiers.new(name="Weighted normals", type="WEIGHTED_NORMAL")
    return obj


def create_text(name, body, location, size, mat, align="CENTER"):
    font_curve = bpy.data.curves.new(type="FONT", name=name + "Curve")
    font_curve.body = body
    font_curve.align_x = align
    font_curve.align_y = "CENTER"
    font_curve.size = size
    font_curve.extrude = 0.025
    obj = bpy.data.objects.new(name, font_curve)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler[0] = math.radians(90)
    obj.data.materials.append(mat)
    return obj


def window_unit(name, x, y, z, mat, facing="front", width=2.2, height=2.8):
    if facing in ("front", "back"):
        box(name + "_recess", (x, y, z), (width + 0.18, 0.12, height + 0.18), mat["stone"], 0.03)
        frame_mat = mat["wood_dark"]
        box(name + "_glass", (x, y - 0.07 if facing == "front" else y + 0.07, z),
            (width - 0.25, 0.08, height - 0.25), mat["glass"], 0.02)
        box(name + "_bar_v", (x, y - 0.13 if facing == "front" else y + 0.13, z),
            (0.09, 0.07, height - 0.25), frame_mat)
        box(name + "_bar_h", (x, y - 0.13 if facing == "front" else y + 0.13, z),
            (width - 0.25, 0.07, 0.09), frame_mat)
        box(name + "_sill", (x, y - 0.15 if facing == "front" else y + 0.15, z - height / 2 - 0.12),
            (width + 0.30, 0.35, 0.18), mat["stone"], 0.05)
    else:
        box(name + "_recess", (x, y, z), (0.12, width + 0.18, height + 0.18), mat["stone"], 0.03)
        frame_mat = mat["wood_dark"]
        box(name + "_glass", (x - 0.07 if facing == "left" else x + 0.07, y, z),
            (0.08, width - 0.25, height - 0.25), mat["glass"], 0.02)
        box(name + "_bar_v", (x - 0.13 if facing == "left" else x + 0.13, y, z),
            (0.07, 0.09, height - 0.25), frame_mat)
        box(name + "_bar_h", (x - 0.13 if facing == "left" else x + 0.13, y, z),
            (0.07, width - 0.25, 0.09), frame_mat)


def door_unit(name, x, y, z, mat, facing="front", width=2.4, height=4.0):
    if facing in ("front", "back"):
        box(name + "_frame", (x, y, z), (width + 0.30, 0.16, height + 0.25), mat["stone"], 0.04)
        box(name + "_panel", (x, y - 0.12 if facing == "front" else y + 0.12, z - 0.05),
            (width - 0.22, 0.12, height - 0.20), mat["wood_dark"], 0.04)
        cylinder(name + "_knob", (x + width * 0.32, y - 0.21 if facing == "front" else y + 0.21, z - 0.15),
                  0.09, 0.12, mat["brass"], 16)
    else:
        box(name + "_frame", (x, y, z), (0.16, width + 0.30, height + 0.25), mat["stone"], 0.04)
        box(name + "_panel", (x - 0.12 if facing == "left" else x + 0.12, y, z - 0.05),
            (0.12, width - 0.22, height - 0.20), mat["wood_dark"], 0.04)


def palm(name, location, mat, height=8.0):
    x, y, z = location
    trunk = cylinder(name + "_trunk", (x, y, z + height / 2), 0.18, height, mat["trunk"], 12)
    trunk.rotation_euler[1] = math.radians(4)
    for i in range(10):
        angle = i * (2 * math.pi / 10)
        length = 2.6
        leaf_z = z + height - 0.1
        bx = x + math.cos(angle) * 0.55
        by = y + math.sin(angle) * 0.55
        ex = x + math.cos(angle) * length
        ey = y + math.sin(angle) * length
        bx2 = (bx + ex) / 2
        by2 = (by + ey) / 2
        leaf = box(name + "_leaf_" + str(i), (bx2, by2, leaf_z),
                   (length * 0.85, 0.18, 0.09), mat["foliage"], 0.05)
        leaf.rotation_euler[2] = -angle
        leaf.rotation_euler[1] = math.radians(-12)


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.curves, bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for datablock in list(datablocks):
            if datablock.users == 0:
                datablocks.remove(datablock)


def setup_world():
    world = bpy.data.worlds.new("Macondo Atmosphere")
    world.use_nodes = True
    nodes = world.node_tree.nodes
    bg = nodes.get("Background")
    bg.inputs["Color"].default_value = (0.62, 0.82, 0.92, 1)
    bg.inputs["Strength"].default_value = 0.65
    bpy.context.scene.world = world


def setup_camera():
    bpy.ops.object.camera_add(location=(42, -46, 31))
    camera = bpy.context.object
    camera.name = "Mansion Camera"
    direction = Vector((0, 0, 5)) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = camera

    bpy.ops.object.light_add(type="SUN", location=(-20, -30, 45))
    sun = bpy.context.object
    sun.name = "Afternoon Sun"
    sun.rotation_euler = (math.radians(28), math.radians(-24), math.radians(-35))
    sun.data.energy = 3.0
    sun.data.color = (1.0, 0.82, 0.58)
    sun.data.angle = math.radians(8)

    bpy.ops.object.light_add(type="AREA", location=(0, -18, 16))
    fill = bpy.context.object
    fill.name = "Courtyard Fill"
    fill.data.energy = 650
    fill.data.color = (0.72, 0.86, 1.0)
    fill.data.shape = "DISK"
    fill.data.size = 18


def build():
    clear_scene()
    setup_world()

    mat = {
        "plaster": material("Warm white plaster", hex_color("#E7DFC8"), 0.78),
        "plaster_shadow": material("Sun-washed plaster", hex_color("#CFC49F"), 0.82),
        "stone": material("River stone", hex_color("#9B8E76"), 0.9),
        "earth": material("Red earth", hex_color("#9A5D38"), 0.95),
        "roof": material("Terracotta tile", hex_color("#A64F32"), 0.82),
        "wood_dark": material("Dark tropical wood", hex_color("#4A3022"), 0.7),
        "wood": material("Warm wood", hex_color("#7A5031"), 0.75),
        "glass": material("Reflections", (0.32, 0.55, 0.62, 1), 0.12, 0.15),
        "brass": material("Brass", (0.72, 0.52, 0.20, 1), 0.25, 0.8),
        "water": material("Courtyard water", (0.20, 0.55, 0.62, 1), 0.08, 0.05),
        "foliage": material("Banana foliage", hex_color("#4F792C"), 0.85),
        "foliage_light": material("New leaves", hex_color("#78A84A"), 0.85),
        "trunk": material("Palm trunk", hex_color("#735137"), 0.92),
        "paving": material("Courtyard paving", hex_color("#BDB39A"), 0.9),
    }

    box("Red earth ground", (0, 0, -0.30), (120, 120, 0.4), mat["earth"], 0.0)
    box("Village road", (-40, 0, -0.04), (36, 8, 0.12), mat["paving"])

    # Main U-shaped courtyard house.
    wall_z = 3.2
    box("Front foundation", (0, -16, 0.30), (34, 8.2, 0.60), mat["stone"], 0.08)
    box("Front wall", (0, -16, wall_z), (34, 8.0, 6.0), mat["plaster"], 0.12)
    box("Left foundation", (-13, -2, 0.30), (8.2, 24, 0.60), mat["stone"], 0.08)
    box("Left wall", (-13, -2, wall_z), (8.0, 24, 6.0), mat["plaster"], 0.12)
    box("Right foundation", (13, -2, 0.30), (8.2, 24, 0.60), mat["stone"], 0.08)
    box("Right wall", (13, -2, wall_z), (8.0, 24, 6.0), mat["plaster"], 0.12)
    box("Rear foundation", (0, 12, 0.30), (34, 8.2, 0.60), mat["stone"], 0.08)
    box("Rear wall", (0, 12, wall_z), (34, 8.0, 6.0), mat["plaster_shadow"], 0.12)

    # Courtyard paving and rear water court.
    box("Inner courtyard", (0, -2, 0.05), (18, 20, 0.12), mat["paving"])
    box("Courtyard fountain base", (0, -2, 0.22), (5.8, 5.8, 0.35), mat["stone"], 0.25)
    cylinder("Fountain pool", (0, -2, 0.48), 2.35, 0.25, mat["water"], 32)
    cylinder("Fountain rim", (0, -2, 0.68), 0.25, 1.40, mat["stone"], 24)
    cylinder("Fountain bowl", (0, -2, 1.28), 1.15, 0.28, mat["stone"], 32)

    # Front veranda and central balcony.
    box("Front veranda floor", (0, -16.2, 0.72), (34, 3.4, 0.18), mat["paving"])
    for x in (-13.5, -9.0, -4.5, 0.0, 4.5, 9.0, 13.5):
        cylinder("Veranda column " + str(x), (x, -17.15, 3.15), 0.28, 5.0, mat["plaster"], 24)
        cylinder("Veranda capital " + str(x), (x, -17.15, 5.65), 0.42, 0.30, mat["plaster"], 24)
    box("Veranda beam", (0, -17.15, 5.9), (29.4, 0.32, 0.32), mat["wood_dark"])

    # Upper-story rooms over the central front and rear blocks.
    box("Upper front wall", (0, -16, 9.1), (34, 8.0, 6.0), mat["plaster"], 0.12)
    box("Upper rear wall", (0, 12, 9.1), (34, 8.0, 6.0), mat["plaster_shadow"], 0.12)
    gable_roof("Front tile roof", 0, -16, 36, 10.5, 12.1, 3.8, mat["roof"])
    gable_roof("Rear tile roof", 0, 12, 36, 10.5, 12.1, 3.8, mat["roof"])
    gable_roof("Left tile roof", -13, -2, 10.5, 26, 6.1, 2.8, mat["roof"])
    gable_roof("Right tile roof", 13, -2, 10.5, 26, 6.1, 2.8, mat["roof"])

    # Windows and doors around the exterior.
    door_unit("Main entrance", 0, -20.08, 2.0, mat)
    for x in (-10.5, -5.5, 5.5, 10.5):
        window_unit("Front window " + str(x), x, -20.02, 3.5, mat)
    for y in (-8.0, 2.0, 7.5):
        window_unit("Left window " + str(y), -17.08, y, 3.5, mat, "left")
        window_unit("Right window " + str(y), 17.08, y, 3.5, mat, "right")
    for x in (-10.5, -5.5, 5.5, 10.5):
        window_unit("Rear window " + str(x), x, 16.03, 3.5, mat, "back")

    for x in (-11.5, -5.5, 0.0, 5.5, 11.5):
        window_unit("Upper front window " + str(x), x, -20.02, 9.0, mat)
    for x in (-11.5, -5.5, 5.5, 11.5):
        window_unit("Upper rear window " + str(x), x, 16.03, 9.0, mat, "back")

    # Balcony and iron-style rail.
    box("Front balcony", (0, -20.55, 6.55), (20.0, 1.45, 0.18), mat["wood"])
    for x in (-10.0, -7.5, -5.0, -2.5, 0.0, 2.5, 5.0, 7.5, 10.0):
        cylinder("Balcony rail " + str(x), (x, -21.20, 7.35), 0.045, 1.35, mat["wood_dark"], 10)
    box("Balcony rail top", (0, -21.20, 8.0), (20.0, 0.08, 0.10), mat["wood_dark"])

    # Interior courtyard doors and arcades.
    for x in (-7.5, -3.5, 3.5, 7.5):
        door_unit("Courtyard door " + str(x), x, -11.92, 2.0, mat)
    for y in (-9.0, -4.0, 1.0, 6.0):
        box("Left arcade column " + str(y), (-9.10, y, 3.0), (0.38, 0.38, 5.8), mat["plaster"], 0.05)
        box("Right arcade column " + str(y), (9.10, y, 3.0), (0.38, 0.38, 5.8), mat["plaster"], 0.05)

    # Dense planting, palms, and banana-like foliage.
    palm("Garden palm left", (-23, 8, 0), mat, 9.2)
    palm("Garden palm right", (24, 2, 0), mat, 8.4)
    palm("Village palm", (-31, 14, 0), mat, 7.4)
    for i, (x, y, s) in enumerate([
        (-22, -7, 2.8), (-20, 1, 2.2), (21, -7, 3.0),
        (21, 8, 2.4), (-5, 19, 2.6), (6, 19, 2.2),
    ]):
        cylinder("Garden trunk " + str(i), (x, y, s * 0.5), 0.10, s, mat["trunk"], 10)
        for j in range(7):
            angle = j * 2 * math.pi / 7
            leaf = box("Garden leaf " + str(i) + "_" + str(j),
                       (x + math.cos(angle) * 0.85, y + math.sin(angle) * 0.85, s),
                       (1.8, 0.22, 0.10),
                       mat["foliage_light"] if j % 2 else mat["foliage"], 0.05)
            leaf.rotation_euler[2] = -angle

    # Dusty foreground path and village-scale cues.
    box("Front path", (0, -29, -0.01), (8, 21, 0.10), mat["paving"])
    for i in range(6):
        x = -25 + i * 10
        box("Road marker " + str(i), (x, -35, 0.08), (1.8, 0.18, 0.16), mat["stone"])

    setup_camera()

    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = OUTPUT_RENDER
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass

    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            obj.select_set(True)

    bpy.ops.wm.save_as_mainfile(filepath=OUTPUT_BLEND)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    build()
