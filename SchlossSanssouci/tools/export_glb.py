import json
import math
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_BLEND = PROJECT_ROOT / "schloss_sanssouci.blend"
OUTPUT_GLB = PROJECT_ROOT / "web" / "public" / "assets" / "sanssouci.glb"


def report_scene():
    scene = bpy.context.scene
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    minimum = Vector((math.inf, math.inf, math.inf))
    maximum = Vector((-math.inf, -math.inf, -math.inf))
    for obj in meshes:
        obj.data.calc_loop_triangles()
        for corner in obj.bound_box:
            point = obj.matrix_world @ Vector(corner)
            minimum.x = min(minimum.x, point.x)
            minimum.y = min(minimum.y, point.y)
            minimum.z = min(minimum.z, point.z)
            maximum.x = max(maximum.x, point.x)
            maximum.y = max(maximum.y, point.y)
            maximum.z = max(maximum.z, point.z)

    image_nodes = []
    unsupported_nodes = set()
    supported_nodes = {
        "OUTPUT_MATERIAL",
        "BSDF_PRINCIPLED",
        "TEX_IMAGE",
        "TEX_COORD",
        "MAPPING",
        "NORMAL_MAP",
        "BUMP",
        "VALUE",
        "RGB",
        "MIX",
        "MIX_RGB",
    }
    for material in bpy.data.materials:
        if not material.use_nodes or not material.node_tree:
            continue
        for node in material.node_tree.nodes:
            if node.type not in supported_nodes:
                unsupported_nodes.add(f"{material.name}: {node.bl_idname}")
            if node.type == "TEX_IMAGE" and node.image:
                image_nodes.append((material.name, node.image))

    missing_images = []
    external_images = []
    for material_name, image in image_nodes:
        if image.packed_file:
            continue
        image_path = Path(bpy.path.abspath(image.filepath))
        if image_path.exists():
            external_images.append(str(image_path))
        else:
            missing_images.append(f"{material_name}: {image.filepath}")

    actions = [action.name for action in bpy.data.actions]
    return {
        "source": str(SOURCE_BLEND),
        "blender": bpy.app.version_string,
        "scene": scene.name,
        "units": scene.unit_settings.system,
        "unit_scale": scene.unit_settings.scale_length,
        "object_count": len(scene.objects),
        "mesh_count": len(meshes),
        "curve_count": sum(obj.type == "CURVE" for obj in scene.objects),
        "triangle_count": sum(len(obj.data.loop_triangles) for obj in meshes),
        "materials": [material.name for material in bpy.data.materials],
        "texture_image_nodes": len(image_nodes),
        "external_images": external_images,
        "missing_images": missing_images,
        "unsupported_shader_nodes": sorted(unsupported_nodes),
        "actions": actions,
        "bounds_blender_z_up": {
            "min": [round(value, 3) for value in minimum],
            "max": [round(value, 3) for value in maximum],
            "dimensions": [round(value, 3) for value in maximum - minimum],
        },
    }


def cube_mesh(name, center, dimensions, material, collection):
    half = [value / 2 for value in dimensions]
    vertices = [
        (-half[0], -half[1], -half[2]),
        (half[0], -half[1], -half[2]),
        (half[0], half[1], -half[2]),
        (-half[0], half[1], -half[2]),
        (-half[0], -half[1], half[2]),
        (half[0], -half[1], half[2]),
        (half[0], half[1], half[2]),
        (-half[0], half[1], half[2]),
    ]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (3, 7, 6, 2),
        (0, 4, 7, 3),
        (1, 2, 6, 5),
    ]
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    collection.objects.link(obj)
    return obj


def remove_object(name):
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise RuntimeError(f"Expected source object is missing: {name}")
    bpy.data.objects.remove(obj, do_unlink=True)


def replace_partition(name, axis, opening_width=1.5, opening_height=2.25):
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise RuntimeError(f"Expected source partition is missing: {name}")
    center = obj.location.copy()
    dimensions = obj.dimensions.copy()
    material = obj.data.materials[0]
    collection = obj.users_collection[0]
    axis_index = 0 if axis == "X" else 1
    total_length = dimensions[axis_index]
    segment_length = (total_length - opening_width) / 2
    if segment_length <= 0 or opening_height >= dimensions.z:
        raise RuntimeError(f"Door opening does not fit partition: {name}")

    for side in (-1, 1):
        piece_dimensions = dimensions.copy()
        piece_dimensions[axis_index] = segment_length
        piece_center = center.copy()
        piece_center[axis_index] += side * (opening_width + segment_length) / 2
        cube_mesh(
            name + (" left jamb wall" if side < 0 else " right jamb wall"),
            piece_center,
            piece_dimensions,
            material,
            collection,
        )

    header_dimensions = dimensions.copy()
    header_dimensions.z -= opening_height
    header_center = center.copy()
    header_center.z += opening_height / 2
    cube_mesh(name + " doorway header", header_center, header_dimensions, material, collection)
    bpy.data.objects.remove(obj, do_unlink=True)


def add_arc_wall_segment(name, center_y, radius_x, radius_y, start, end, segments, material, collection):
    vertices = []
    faces = []
    for index in range(segments + 1):
        angle = start + (end - start) * index / segments
        x = radius_x * math.cos(angle)
        y = center_y - radius_y * math.sin(angle)
        vertices.extend([
            (x, y, 0.08),
            (x, y, 5.35),
            (x * 0.96, y + 0.04, 0.08),
            (x * 0.96, y + 0.04, 5.35),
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
    last = segments * 4
    faces.extend([(0, 1, 3, 2), (last, last + 2, last + 3, last + 1)])
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def create_marble_hall_side_openings():
    west = bpy.data.objects.get("Marble Hall west and south enclosure")
    east = bpy.data.objects.get("Marble Hall east and south enclosure")
    if west is None or east is None:
        raise RuntimeError("The Marble Hall enclosure does not match the expected source model.")
    material = west.data.materials[0]
    collection = west.users_collection[0]
    for obj in (west, east):
        bpy.data.objects.remove(obj, do_unlink=True)

    intervals = (
        (0.18, math.pi - 0.18),
        (math.pi + 0.18, 1.5 * math.pi - 0.20),
        (1.5 * math.pi + 0.20, 2 * math.pi - 0.18),
    )
    for index, (start, end) in enumerate(intervals, 1):
        add_arc_wall_segment(
            f"Runtime Marble Hall enclosure {index}",
            center_y=-1.0,
            radius_x=10.1,
            radius_y=6.2,
            start=start,
            end=end,
            segments=max(8, round((end - start) * 12)),
            material=material,
            collection=collection,
        )

    for name in (
        "Marble Hall window 1 glazing",
        "Marble Hall window 1 sill",
        "Marble Hall window 9 glazing",
        "Marble Hall window 9 sill",
    ):
        remove_object(name)


def prepare_walkable_runtime_scene():
    shell = bpy.data.collections.get("Palace shell")
    if shell is None:
        raise RuntimeError("The source scene does not contain its Palace shell collection.")

    # Replace the north-facing centre bay with a full-height visitor entrance.
    lower = bpy.data.objects.get("Court bay 8 lower wall")
    glazing = bpy.data.objects.get("Court bay 8 glazing")
    if lower is None or glazing is None:
        raise RuntimeError("The north entrance bay geometry did not match the expected source model.")
    lower_center = lower.location.copy()
    lower_dimensions = lower.dimensions.copy()
    lower_material = lower.data.materials[0]
    side_width = (lower_dimensions.x - 2.5) / 2
    for side in (-1, 1):
        cube_mesh(
            "Runtime entrance side wall",
            lower_center + Vector((side * (2.5 + side_width) / 2, 0, 0)),
            (side_width, lower_dimensions.y, lower_dimensions.z),
            lower_material,
            shell,
        )
    bpy.data.objects.remove(lower, do_unlink=True)

    base_course = bpy.data.objects.get("North facade base course")
    if base_course is None:
        raise RuntimeError("The north facade base course is missing from the source model.")
    base_center = base_course.location.copy()
    base_dimensions = base_course.dimensions.copy()
    base_material = base_course.data.materials[0]
    base_width = (base_dimensions.x - 2.5) / 2
    for side in (-1, 1):
        cube_mesh(
            "Runtime entrance base-course side",
            base_center + Vector((side * (2.5 + base_width) / 2, 0, 0)),
            (base_width, base_dimensions.y, base_dimensions.z),
            base_material,
            shell,
        )
    bpy.data.objects.remove(base_course, do_unlink=True)

    for name, x in (("Court pilaster 7", -1.55), ("Court pilaster 8", 1.55)):
        pilaster = bpy.data.objects.get(name)
        if pilaster is None:
            raise RuntimeError(f"The north entrance pilaster is missing: {name}")
        pilaster.location.x = x

    transom_material = glazing.data.materials[0]
    transom = cube_mesh(
        "Runtime entrance transom glazing",
        (0, glazing.location.y, 3.35),
        (2.5, glazing.dimensions.y, 1.8),
        transom_material,
        shell,
    )
    transom["runtime_transom"] = True
    bpy.data.objects.remove(glazing, do_unlink=True)
    remove_object("Court bay 8 sill")

    # Keep the new threshold visible and add simple jambs without closing the path.
    stone = bpy.data.materials.get("Limestone trim")
    cube_mesh("Runtime entrance left jamb", (-1.25, 7.5, 1.18), (0.16, 0.6, 2.36), stone, shell)
    cube_mesh("Runtime entrance right jamb", (1.25, 7.5, 1.18), (0.16, 0.6, 2.36), stone, shell)
    cube_mesh("Runtime entrance lintel", (0, 7.5, 2.38), (2.66, 0.6, 0.18), stone, shell)

    create_marble_hall_side_openings()

    for obj in list(bpy.data.objects):
        name = obj.name
        if name == "Room partition" or name.startswith("Room partition."):
            replace_partition(name, "Y")
        elif name in ("Gallery front partition west", "Service partition"):
            replace_partition(name, "X", opening_width=1.7)
        elif name in ("Vestibule west partition", "Vestibule east partition"):
            replace_partition(name, "Y", opening_width=1.5)

    # Plan labels/compass are authoring aids, not part of the walkable scene.
    for obj in list(bpy.data.objects):
        if obj.type == "FONT" or obj.name in ("North arrow stem", "North arrow head"):
            bpy.data.objects.remove(obj, do_unlink=True)


def validate_glb(path):
    with path.open("rb") as file:
        header = file.read(12)
        if len(header) != 12:
            raise RuntimeError("The exported GLB header is incomplete.")
        magic, version, declared_length = struct.unpack("<4sII", header)
        if magic != b"glTF" or version != 2 or declared_length != path.stat().st_size:
            raise RuntimeError("The exported file is not a valid complete glTF 2.0 binary.")
        chunk_length, chunk_type = struct.unpack("<II", file.read(8))
        json_chunk = file.read(chunk_length)
        if chunk_type != 0x4E4F534A:
            raise RuntimeError("The GLB does not begin with a JSON scene chunk.")
    gltf = json.loads(json_chunk.decode("utf-8").rstrip(" \t\r\n\0"))
    return {
        "version": gltf.get("asset", {}).get("version"),
        "nodes": len(gltf.get("nodes", [])),
        "meshes": len(gltf.get("meshes", [])),
        "materials": len(gltf.get("materials", [])),
        "images": len(gltf.get("images", [])),
        "animations": len(gltf.get("animations", [])),
    }


def main():
    loaded_source = Path(bpy.data.filepath).resolve()
    if loaded_source != SOURCE_BLEND.resolve():
        raise RuntimeError(
            f"Open the original model before exporting. Expected {SOURCE_BLEND}, got {loaded_source}"
        )

    report = report_scene()
    print("SOURCE SCENE REPORT")
    print(json.dumps(report, indent=2))
    if report["missing_images"]:
        raise RuntimeError("One or more referenced image textures are missing.")
    if report["unsupported_shader_nodes"]:
        print("WARNING: Review materials with shader nodes not explicitly recognized by this report.")
    if report["external_images"]:
        print("NOTE: GLB export embeds the referenced external image textures.")
    if report["actions"]:
        print("NOTE: Animation actions exist; the initial MVP export intentionally omits animation.")

    prepare_walkable_runtime_scene()
    OUTPUT_GLB.parent.mkdir(parents=True, exist_ok=True)
    result = bpy.ops.export_scene.gltf(
        filepath=str(OUTPUT_GLB),
        export_format="GLB",
        export_yup=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_animations=False,
        export_cameras=False,
        export_lights=False,
        export_extras=True,
    )
    if "FINISHED" not in result or not OUTPUT_GLB.is_file():
        raise RuntimeError(f"Blender failed to export the GLB: {result}")

    exported = validate_glb(OUTPUT_GLB)
    if exported["nodes"] == 0 or exported["meshes"] == 0:
        raise RuntimeError(f"The exported GLB is empty: {exported}")
    print("GLB VALIDATION")
    print(json.dumps({
        **exported,
        "path": str(OUTPUT_GLB),
        "bytes": OUTPUT_GLB.stat().st_size,
        "axis_conversion": "Blender Z-up to glTF Y-up (export_yup=True)",
        "source_blend_modified": False,
    }, indent=2))


if __name__ == "__main__":
    main()
