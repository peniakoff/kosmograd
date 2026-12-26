"""Render menu icons and review pictures from the preview OBJ files.

    python tools/build_assets.py --preview DIR
    blender --factory-startup -b --python blender/scripts/render_icons.py -- DIR

Writes DIR/<asset>.png (review) and DIR/<asset>_icon.png (96 x 96).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def material(name: str, folder: Path) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    image = nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(folder / f"{name}.png"), check_existing=True)
    shader = nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = 0.8
    mat.node_tree.links.new(image.outputs["Color"], shader.inputs["Base Color"])
    mat.use_backface_culling = True
    return mat


def render(path: Path, turn: float) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.wm.obj_import(filepath=str(path), forward_axis="NEGATIVE_Z", up_axis="Y")
    objects = [o for o in scene.objects if o.type == "MESH"]
    for obj in objects:
        for slot in obj.material_slots:
            slot.material = material(slot.material.name.split(".")[0], path.parent)
    points = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    low = Vector(min(p[i] for p in points) for i in range(3))
    high = Vector(max(p[i] for p in points) for i in range(3))
    centre = (low + high) / 2

    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.type = "ORTHO"
    pitch = math.radians(28)
    direction = Vector((math.cos(turn) * math.cos(pitch), math.sin(turn) * math.cos(pitch), math.sin(pitch)))
    camera.location = centre + direction * 150
    camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    camera.data.clip_end = 500
    scene.collection.objects.link(camera)
    scene.camera = camera
    bpy.context.view_layer.update()
    inverse = camera.matrix_world.inverted()
    seen = [inverse @ p for p in points]
    camera.data.ortho_scale = 1.06 * max(
        max(p.x for p in seen) - min(p.x for p in seen), max(p.y for p in seen) - min(p.y for p in seen)
    )

    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(48), 0, turn + math.radians(125))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.8, 0.9, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    scene.world = world
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue
    for size, suffix in ((900, ""), (96, "_icon")):
        scene.render.resolution_x = scene.render.resolution_y = size
        scene.render.filepath = str(path.with_name(f"{path.stem}{suffix}.png"))
        bpy.ops.render.render(write_still=True)


folder = Path(sys.argv[sys.argv.index("--") + 1])
for source in sorted(folder.glob("kosm_*.obj")):
    render(source, math.radians(-40))
