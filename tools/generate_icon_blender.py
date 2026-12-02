import bpy
import bmesh
import math
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(SCRIPT_DIR, "assets")
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render(size=512, samples=56):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6

    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'

    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - Punchy'
    except Exception:
        pass
    scene.view_settings.exposure = 0.12


def setup_world(strength=0.62):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("IconWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.38, 0.29, 0.22, 1.0)
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_ortho_camera(ortho_scale=2.05, z=5.0):
    cam_data = bpy.data.cameras.new("OrthoCam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = ortho_scale
    cam_obj = bpy.data.objects.new("OrthoCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, 0.0, z)
    bpy.context.scene.camera = cam_obj


def add_lights():
    key_data = bpy.data.lights.new("KeyLight", type='AREA')
    key_data.energy = 165.0
    key_data.size = 2.4
    key_data.color = (1.0, 0.91, 0.78)
    key_obj = bpy.data.objects.new("KeyLight", key_data)
    bpy.context.collection.objects.link(key_obj)
    key_obj.location = (-2.2, 2.0, 3.6)
    key_obj.rotation_euler = (math.radians(30), math.radians(-30), 0.0)

    fill_data = bpy.data.lights.new("FillLight", type='AREA')
    fill_data.energy = 50.0
    fill_data.size = 3.2
    fill_data.color = (0.84, 0.88, 0.96)
    fill_obj = bpy.data.objects.new("FillLight", fill_data)
    bpy.context.collection.objects.link(fill_obj)
    fill_obj.location = (2.6, -2.2, 3.2)
    fill_obj.rotation_euler = (math.radians(-28), math.radians(32), 0.0)


def make_mat(name, col_a, col_b, roughness=0.5, noise_scale=6.0, bump_strength=0.10, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = noise_scale
    n1.inputs["Detail"].default_value = 7.0
    n1.inputs["Roughness"].default_value = 0.6

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*col_a, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (*col_b, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.015

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def set_smooth(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True


def create_lathe(name, profile, segments=96, mat=None):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r <= 1e-5:
            rings.append([bm.verts.new((0.0, 0.0, z))])
        else:
            ring = []
            for i in range(segments):
                a = 2.0 * math.pi * i / segments
                ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
            rings.append(ring)
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        if len(r0) == 1 and len(r1) > 1:
            for i in range(segments):
                bm.faces.new((r0[0], r1[i], r1[(i + 1) % segments]))
        elif len(r0) > 1 and len(r1) == 1:
            for i in range(segments):
                bm.faces.new((r0[i], r0[(i + 1) % segments], r1[0]))
        else:
            for i in range(segments):
                ni = (i + 1) % segments
                bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(obj)
    if mat:
        obj.data.materials.append(mat)
    return obj


def add_piece(x, y, z, mat_body, mat_ring, scale=0.19):
    profile = [
        (0.0,  0.0),
        (0.88 * scale, 0.0),
        (0.98 * scale, 0.09 * scale),
        (1.00 * scale, 0.20 * scale),
        (0.96 * scale, 0.30 * scale),
        (0.84 * scale, 0.38 * scale),
        (0.66 * scale, 0.39 * scale),
        (0.50 * scale, 0.35 * scale),
        (0.0,  0.34 * scale),
    ]
    p = create_lathe("IconPiece", profile, segments=64, mat=mat_body)
    p.location = (x, y, z)

    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.66 * scale,
        minor_radius=0.045 * scale,
        major_segments=48,
        minor_segments=12,
        location=(x, y, z + 0.385 * scale),
    )
    r = bpy.context.active_object
    r.scale = (1.0, 1.0, 0.55)
    set_smooth(r)
    r.data.materials.append(mat_ring)


def render_icon():
    clear_scene()
    setup_render(512, samples=56)
    setup_world()
    add_ortho_camera(ortho_scale=2.06, z=5.0)
    add_lights()

    # Shadow catcher
    bpy.ops.mesh.primitive_plane_add(size=6.0, location=(0.0, 0.0, -0.06))
    bpy.context.active_object.is_shadow_catcher = True

    mat_stone  = make_mat("IconStone",  (0.56, 0.46, 0.34), (0.76, 0.67, 0.52), roughness=0.65, noise_scale=5.0)
    mat_wood   = make_mat("IconWood",   (0.14, 0.065, 0.038), (0.28, 0.14, 0.085), roughness=0.44, noise_scale=7.0)
    mat_bronze = make_mat("IconBronze", (0.50, 0.35, 0.15), (0.82, 0.64, 0.32), roughness=0.32, noise_scale=10.0, bump_strength=0.05, metallic=0.80)
    mat_track  = make_mat("IconTrack",  (0.14, 0.07, 0.044), (0.22, 0.12, 0.075), roughness=0.52, noise_scale=8.0)

    mat_black  = make_mat("IconBlack",  (0.028, 0.028, 0.032), (0.075, 0.072, 0.080), roughness=0.30, noise_scale=5.0)
    mat_ivory  = make_mat("IconIvory",  (0.84, 0.76, 0.60), (0.98, 0.93, 0.82), roughness=0.28, noise_scale=5.0)

    # Thick circular board slab + bold rim for small-icon readability
    create_lathe("Slab", [
        (0.0, -0.06), (0.84, -0.06), (0.85, 0.04), (0.0, 0.04)
    ], segments=128, mat=mat_stone)

    create_lathe("Rim", [
        (0.83, -0.06), (0.93, -0.06), (0.95, -0.02), (0.95, 0.055),
        (0.92, 0.092), (0.88, 0.098), (0.84, 0.085), (0.83, 0.04), (0.83, -0.06)
    ], segments=128, mat=mat_wood)

    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.888, minor_radius=0.015,
        major_segments=128, minor_segments=16, location=(0.0, 0.0, 0.094)
    )
    trim = bpy.context.active_object
    set_smooth(trim)
    trim.data.materials.append(mat_bronze)

    # Bold octagon tracks + spokes
    r_node = 0.65
    pts = []
    for i in range(8):
        ang = i * (2.0 * math.pi / 8.0) + math.pi / 2.0
        pts.append((r_node * math.cos(ang), r_node * math.sin(ang)))

    def add_bar(p1, p2, w=0.042):
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        length = math.hypot(dx, dy)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=((p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5, 0.048))
        b = bpy.context.active_object
        b.scale = (length, w, 0.018)
        b.rotation_euler = (0.0, 0.0, math.atan2(dy, dx))
        bpy.ops.object.transform_apply(scale=True)
        set_smooth(b)
        b.data.materials.append(mat_track)

    for i in range(8):
        add_bar(pts[i], pts[(i + 1) % 8])
        add_bar((0.0, 0.0), pts[i])

    # Bold center antique bronze water-hole ring
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.115, minor_radius=0.026,
        major_segments=64, minor_segments=16, location=(0.0, 0.0, 0.062)
    )
    c_ring = bpy.context.active_object
    set_smooth(c_ring)
    c_ring.data.materials.append(mat_bronze)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=0.038, location=(0.0, 0.0, 0.052))
    c_dot = bpy.context.active_object
    c_dot.scale = (1.0, 1.0, 0.5)
    set_smooth(c_dot)
    c_dot.data.materials.append(mat_bronze)

    # 3 Basalt pieces on top (indices 7, 0, 1) and 3 Ivory pieces on bottom (indices 3, 4, 5)
    for idx in (7, 0, 1):
        add_piece(pts[idx][0], pts[idx][1], 0.042, mat_black, mat_bronze, scale=0.175)
    for idx in (3, 4, 5):
        add_piece(pts[idx][0], pts[idx][1], 0.042, mat_ivory, mat_bronze, scale=0.175)

    bpy.context.scene.render.filepath = os.path.join(OUT_DIR, "icon.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render_icon()
    print("=== ICON RENDERED ===")
