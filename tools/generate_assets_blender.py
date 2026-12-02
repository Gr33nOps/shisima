import bpy
import bmesh
import math
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(SCRIPT_DIR, "assets")
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render(res_x, res_y, transparent=True, samples=48):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = transparent
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'

    # Clean, warm filmlike color management
    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - Punchy'
    except Exception:
        try:
            scene.view_settings.look = 'None'
        except Exception:
            pass
    scene.view_settings.exposure = 0.05


def setup_world(strength=0.55):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("HistoricalWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.36, 0.28, 0.22, 1.0)
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_ortho_camera(ortho_scale=2.0, z=5.0):
    cam_data = bpy.data.cameras.new("OrthoCam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = ortho_scale
    cam_data.clip_start = 0.1
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new("OrthoCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, 0.0, z)
    cam_obj.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.scene.camera = cam_obj
    return cam_obj


def add_studio_lights(scale=1.0):
    # Warm key light from top-left (classic historical museum lighting)
    key_data = bpy.data.lights.new("KeyLight", type='AREA')
    key_data.energy = 140.0 * scale * scale
    key_data.size = 2.4 * scale
    key_data.color = (1.0, 0.91, 0.78)
    key_obj = bpy.data.objects.new("KeyLight", key_data)
    bpy.context.collection.objects.link(key_obj)
    key_obj.location = (-2.2 * scale, 2.0 * scale, 3.6 * scale)
    key_obj.rotation_euler = (math.radians(30), math.radians(-30), 0.0)

    # Cool-neutral soft fill from bottom-right
    fill_data = bpy.data.lights.new("FillLight", type='AREA')
    fill_data.energy = 45.0 * scale * scale
    fill_data.size = 3.2 * scale
    fill_data.color = (0.82, 0.86, 0.96)
    fill_obj = bpy.data.objects.new("FillLight", fill_data)
    bpy.context.collection.objects.link(fill_obj)
    fill_obj.location = (2.6 * scale, -2.2 * scale, 3.2 * scale)
    fill_obj.rotation_euler = (math.radians(-28), math.radians(32), 0.0)

    # Subtle top rim light to catch carved bevels
    rim_data = bpy.data.lights.new("RimLight", type='AREA')
    rim_data.energy = 50.0 * scale * scale
    rim_data.size = 1.6 * scale
    rim_data.color = (1.0, 0.95, 0.85)
    rim_obj = bpy.data.objects.new("RimLight", rim_data)
    bpy.context.collection.objects.link(rim_obj)
    rim_obj.location = (0.4 * scale, 2.8 * scale, 2.4 * scale)
    rim_obj.rotation_euler = (math.radians(48), math.radians(8), 0.0)


def add_shadow_catcher(z=-0.06, size=6.0):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0.0, 0.0, z))
    plane = bpy.context.active_object
    plane.name = "ShadowCatcher"
    plane.is_shadow_catcher = True
    return plane


def make_stone_material(name, col_a, col_b, roughness=0.62, noise_scale=7.0, bump_strength=0.14, metallic=0.0, stretch=(1.0, 1.0, 1.0)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = stretch

    noise1 = nt.nodes.new("ShaderNodeTexNoise")
    noise1.inputs["Scale"].default_value = noise_scale
    noise1.inputs["Detail"].default_value = 8.0
    noise1.inputs["Roughness"].default_value = 0.62

    noise2 = nt.nodes.new("ShaderNodeTexNoise")
    noise2.inputs["Scale"].default_value = noise_scale * 3.5
    noise2.inputs["Detail"].default_value = 6.0
    noise2.inputs["Roughness"].default_value = 0.55

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*col_a, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (*col_b, 1.0)

    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.inputs["From Min"].default_value = 0.2
    rough_map.inputs["From Max"].default_value = 0.8
    rough_map.inputs["To Min"].default_value = max(0.08, roughness - 0.14)
    rough_map.inputs["To Max"].default_value = min(0.96, roughness + 0.14)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.015

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic

    out = nt.nodes.new("ShaderNodeOutputMaterial")

    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise1.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise2.inputs["Vector"])
    nt.links.new(noise1.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise2.outputs["Fac"], rough_map.inputs["Value"])
    nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(noise2.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def set_smooth(obj):
    if obj.type != 'MESH':
        return
    for poly in obj.data.polygons:
        poly.use_smooth = True


def add_bevel(obj, width=0.01, segments=4):
    mod = obj.modifiers.new("Bevel", type='BEVEL')
    mod.width = width
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    mod.angle_limit = math.radians(30)


def create_lathe_mesh(name, profile_rz, segments=96, material=None):
    """Create a smooth rotational 3D mesh from a list of (radius, z) points."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    rings = []
    for r, z in profile_rz:
        if r <= 1e-5:
            v = bm.verts.new((0.0, 0.0, z))
            rings.append([v])
        else:
            ring = []
            for i in range(segments):
                ang = (2.0 * math.pi * i) / segments
                ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            rings.append(ring)

    for k in range(len(rings) - 1):
        r0 = rings[k]
        r1 = rings[k + 1]
        if len(r0) == 1 and len(r1) > 1:
            for i in range(segments):
                bm.faces.new((r0[0], r1[i], r1[(i + 1) % segments]))
        elif len(r0) > 1 and len(r1) == 1:
            for i in range(segments):
                bm.faces.new((r0[i], r0[(i + 1) % segments], r1[0]))
        elif len(r0) > 1 and len(r1) > 1:
            for i in range(segments):
                ni = (i + 1) % segments
                bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    set_smooth(obj)
    if material:
        obj.data.materials.append(material)
    return obj


# =============================================================================
# 1. HISTORICAL 3D SHISIMA BOARD (1024x1024)
#    Exact node radius = 0.71875 in ortho_scale=2.0 -> 368 / 1024 px!
# =============================================================================
def build_and_render_board():
    clear_scene()
    setup_render(1024, 1024, transparent=True, samples=56)
    setup_world(strength=0.52)
    add_ortho_camera(ortho_scale=2.0, z=5.0)
    add_studio_lights(scale=1.0)
    add_shadow_catcher(z=-0.06, size=6.0)

    mat_stone = make_stone_material(
        "AgedSandstone",
        col_a=(0.58, 0.48, 0.35),
        col_b=(0.76, 0.67, 0.52),
        roughness=0.68,
        noise_scale=6.0,
        bump_strength=0.14,
    )
    mat_wood_rim = make_stone_material(
        "AgedAcaciaWood",
        col_a=(0.14, 0.065, 0.038),
        col_b=(0.28, 0.14, 0.085),
        roughness=0.46,
        noise_scale=8.0,
        bump_strength=0.16,
        stretch=(1.0, 2.2, 1.0),
    )
    mat_bronze = make_stone_material(
        "AntiqueBronze",
        col_a=(0.45, 0.31, 0.14),
        col_b=(0.68, 0.51, 0.26),
        roughness=0.38,
        noise_scale=12.0,
        bump_strength=0.06,
        metallic=0.72,
    )
    mat_track = make_stone_material(
        "CarvedTrack",
        col_a=(0.13, 0.065, 0.042),
        col_b=(0.21, 0.11, 0.07),
        roughness=0.55,
        noise_scale=10.0,
        bump_strength=0.12,
    )
    mat_well = make_stone_material(
        "SocketWell",
        col_a=(0.44, 0.36, 0.26),
        col_b=(0.56, 0.47, 0.35),
        roughness=0.72,
        noise_scale=9.0,
        bump_strength=0.12,
    )

    # Main carved stone slab (R = 0.855, top at Z = 0.04)
    slab_profile = [
        (0.0,   -0.06),
        (0.84,  -0.06),
        (0.855, -0.04),
        (0.855,  0.025),
        (0.84,   0.04),
        (0.0,    0.04),
    ]
    create_lathe_mesh("BoardSlab", slab_profile, segments=128, material=mat_stone)

    # Raised antique carved wooden outer rim (R = 0.845..0.918, top at Z = 0.072)
    rim_profile = [
        (0.84,  -0.06),
        (0.912, -0.06),
        (0.922, -0.03),
        (0.922,  0.045),
        (0.908,  0.068),
        (0.880,  0.074),
        (0.855,  0.066),
        (0.842,  0.040),
        (0.840, -0.06),
    ]
    create_lathe_mesh("BoardRim", rim_profile, segments=128, material=mat_wood_rim)

    # Subtle inlaid antique bronze ring on the wooden rim
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.882,
        minor_radius=0.0065,
        major_segments=128,
        minor_segments=20,
        location=(0.0, 0.0, 0.072),
    )
    trim = bpy.context.active_object
    trim.name = "BronzeTrim"
    set_smooth(trim)
    trim.data.materials.append(mat_bronze)

    # Exact 8 outer node coordinates (matching Board::point(0..7))
    # Note: In Blender top-down view, +Y is UP on screen, while in Raylib +Y is DOWN.
    # Because the octagon is symmetric vertically (0 at top, 4 at bottom, 1/7 symmetric, 2/6 symmetric, 3/5 symmetric),
    # all 8 node positions map identically!
    r_node = 368.0 / 512.0  # 0.71875 -> exactly 368px from center in 1024x1024!
    outer_pts = []
    for i in range(8):
        ang = i * (2.0 * math.pi / 8.0) + math.pi / 2.0  # i=0 at top (+Y)
        outer_pts.append((r_node * math.cos(ang), r_node * math.sin(ang)))

    def add_track_bar(p1, p2, trim1=0.050, trim2=0.050, width=0.022, height=0.012, z_base=0.038):
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        full_len = math.hypot(dx, dy)
        length = max(0.01, full_len - trim1 - trim2)
        ux, uy = dx / full_len, dy / full_len
        sx = p1[0] + ux * trim1
        sy = p1[1] + uy * trim1
        ex = p2[0] - ux * trim2
        ey = p2[1] - uy * trim2
        mx = (sx + ex) * 0.5
        my = (sy + ey) * 0.5
        angle = math.atan2(dy, dx)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(mx, my, z_base + height * 0.5))
        bar = bpy.context.active_object
        bar.scale = (length, width, height)
        bar.rotation_euler = (0.0, 0.0, angle)
        bpy.ops.object.transform_apply(scale=True)
        add_bevel(bar, width=0.004, segments=3)
        set_smooth(bar)
        bar.data.materials.append(mat_track)

    # Outer octagon tracks + 8 radial spokes (trimmed cleanly at each socket rim)
    for i in range(8):
        add_track_bar(outer_pts[i], outer_pts[(i + 1) % 8], trim1=0.050, trim2=0.050)
        add_track_bar((0.0, 0.0), outer_pts[i], trim1=0.068, trim2=0.050)

    # 8 outer carved node sockets (beveled ring + recessed hollow)
    for i, (px, py) in enumerate(outer_pts):
        socket_ring = [
            (0.038, 0.038),
            (0.062, 0.038),
            (0.060, 0.054),
            (0.050, 0.058),
            (0.042, 0.052),
            (0.038, 0.038),
        ]
        ring = create_lathe_mesh(f"SocketRing_{i}", socket_ring, segments=48, material=mat_track)
        ring.location = (px, py, 0.0)

        well = create_lathe_mesh(
            f"SocketWell_{i}",
            [(0.0, 0.042), (0.043, 0.045), (0.043, 0.036), (0.0, 0.036)],
            segments=36,
            material=mat_well,
        )
        well.location = (px, py, 0.0)

        # Tiny bronze center pin
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.011, location=(px, py, 0.042))
        dot = bpy.context.active_object
        dot.scale = (1.0, 1.0, 0.5)
        set_smooth(dot)
        dot.data.materials.append(mat_bronze)

    # Center "Shisima" (Water Hole) socket - accented with antique bronze ring
    c_ring = [
        (0.052, 0.038),
        (0.080, 0.038),
        (0.078, 0.058),
        (0.066, 0.063),
        (0.056, 0.056),
        (0.052, 0.038),
    ]
    create_lathe_mesh("CenterSocketRing", c_ring, segments=64, material=mat_track)

    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.066,
        minor_radius=0.007,
        major_segments=64,
        minor_segments=16,
        location=(0.0, 0.0, 0.062),
    )
    c_bronze = bpy.context.active_object
    set_smooth(c_bronze)
    c_bronze.data.materials.append(mat_bronze)

    create_lathe_mesh(
        "CenterWell",
        [(0.0, 0.042), (0.055, 0.046), (0.055, 0.036), (0.0, 0.036)],
        segments=48,
        material=mat_well,
    )

    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=0.015, location=(0.0, 0.0, 0.043))
    c_dot = bpy.context.active_object
    c_dot.scale = (1.0, 1.0, 0.5)
    set_smooth(c_dot)
    c_dot.data.materials.append(mat_bronze)

    # Save the .blend file of the board so the user can also inspect/edit it in Blender!
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "shisima_board.blend"))

    bpy.context.scene.render.filepath = os.path.join(OUT_DIR, "board.png")
    bpy.ops.render.render(write_still=True)


# =============================================================================
# 2. HISTORICAL 3D CARVED STONE GAME PIECES (256x256)
# =============================================================================
def build_and_render_piece(filename, col_a, col_b, ring_col_a, ring_col_b, roughness=0.34, metallic_ring=0.0):
    clear_scene()
    setup_render(256, 256, transparent=True, samples=48)
    setup_world(strength=0.60)
    add_ortho_camera(ortho_scale=2.0, z=5.0)
    add_studio_lights(scale=1.0)
    add_shadow_catcher(z=0.0, size=6.0)

    mat_body = make_stone_material(
        "PieceStone",
        col_a=col_a,
        col_b=col_b,
        roughness=roughness,
        noise_scale=4.5,
        bump_strength=0.10,
    )
    mat_inlay = make_stone_material(
        "PieceInlay",
        col_a=ring_col_a,
        col_b=ring_col_b,
        roughness=0.35,
        noise_scale=9.0,
        bump_strength=0.05,
        metallic=metallic_ring,
    )

    # Hand-carved pebble-disc silhouette (radius ~0.75 -> 96/128 = 0.75 of half-width)
    # Gentle domed rim, subtle recessed dish on top for tactile historical feel
    profile = [
        (0.0,  0.0),
        (0.68, 0.0),
        (0.75, 0.06),
        (0.77, 0.14),
        (0.75, 0.22),
        (0.68, 0.29),
        (0.58, 0.32),
        (0.50, 0.305),
        (0.42, 0.285),
        (0.24, 0.275),
        (0.0,  0.272),
    ]
    create_lathe_mesh("StonePiece", profile, segments=96, material=mat_body)

    # Subtle carved/inlaid concentric ring on top face
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.51,
        minor_radius=0.022,
        major_segments=80,
        minor_segments=16,
        location=(0.0, 0.0, 0.308),
    )
    ring = bpy.context.active_object
    ring.scale = (1.0, 1.0, 0.55)
    set_smooth(ring)
    ring.data.materials.append(mat_inlay)

    bpy.context.scene.render.filepath = os.path.join(OUT_DIR, filename)
    bpy.ops.render.render(write_still=True)


# =============================================================================
# 3. HISTORICAL 3D CARVED WOODEN BUTTON (256x64, 9-slice friendly)
# =============================================================================
def build_and_render_button():
    clear_scene()
    setup_render(256, 64, transparent=True, samples=40)
    setup_world(strength=0.65)
    add_ortho_camera(ortho_scale=4.0, z=5.0)
    add_studio_lights(scale=1.5)
    add_shadow_catcher(z=0.0, size=10.0)

    mat_wood = make_stone_material(
        "ButtonWood",
        col_a=(0.17, 0.08, 0.048),
        col_b=(0.28, 0.14, 0.085),
        roughness=0.45,
        noise_scale=5.0,
        bump_strength=0.10,
        stretch=(0.5, 3.0, 1.0),
    )
    mat_bronze = make_stone_material(
        "ButtonBronze",
        col_a=(0.48, 0.34, 0.16),
        col_b=(0.72, 0.55, 0.30),
        roughness=0.35,
        noise_scale=10.0,
        bump_strength=0.05,
        metallic=0.72,
    )

    # Outer bronze frame slab
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.08))
    frame = bpy.context.active_object
    frame.scale = (3.86, 0.86, 0.16)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(frame, width=0.08, segments=5)
    set_smooth(frame)
    frame.data.materials.append(mat_bronze)

    # Inner carved mahogany face
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.105))
    inner = bpy.context.active_object
    inner.scale = (3.66, 0.66, 0.14)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(inner, width=0.05, segments=4)
    set_smooth(inner)
    inner.data.materials.append(mat_wood)

    bpy.context.scene.render.filepath = os.path.join(OUT_DIR, "button.png")
    bpy.ops.render.render(write_still=True)


# =============================================================================
# 4. SEAMLESS HISTORICAL 3D DARK TABLETOP TILE (256x256, 100% tileable 4D noise)
# =============================================================================
def build_and_render_bg_tile():
    clear_scene()
    setup_render(256, 256, transparent=False, samples=32)
    setup_world(strength=0.9)
    add_ortho_camera(ortho_scale=2.0, z=5.0)

    # Even overhead lighting so tile edges match seamlessly!
    light_data = bpy.data.lights.new("EvenSun", type='SUN')
    light_data.energy = 1.6
    light_data.angle = math.radians(25)
    light_data.color = (1.0, 0.92, 0.82)
    light_obj = bpy.data.objects.new("EvenSun", light_data)
    bpy.context.collection.objects.link(light_obj)
    light_obj.rotation_euler = (math.radians(18), math.radians(-18), 0.0)

    bpy.ops.mesh.primitive_plane_add(size=2.0, location=(0.0, 0.0, 0.0))
    plane = bpy.context.active_object

    # Build a mathematically seamless 4D-torus noise aged-wood/earth tabletop shader
    mat = bpy.data.materials.new("SeamlessTabletop")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    uv = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])

    # Convert u, v in [0,1] -> 2*pi*u, 2*pi*v
    tau = 2.0 * math.pi
    mul_u = nt.nodes.new("ShaderNodeMath")
    mul_u.operation = 'MULTIPLY'
    mul_u.inputs[1].default_value = tau
    nt.links.new(sep.outputs["X"], mul_u.inputs[0])

    mul_v = nt.nodes.new("ShaderNodeMath")
    mul_v.operation = 'MULTIPLY'
    mul_v.inputs[1].default_value = tau
    nt.links.new(sep.outputs["Y"], mul_v.inputs[0])

    cos_u = nt.nodes.new("ShaderNodeMath"); cos_u.operation = 'COSINE'
    sin_u = nt.nodes.new("ShaderNodeMath"); sin_u.operation = 'SINE'
    cos_v = nt.nodes.new("ShaderNodeMath"); cos_v.operation = 'COSINE'
    sin_v = nt.nodes.new("ShaderNodeMath"); sin_v.operation = 'SINE'

    nt.links.new(mul_u.outputs["Value"], cos_u.inputs[0])
    nt.links.new(mul_u.outputs["Value"], sin_u.inputs[0])
    nt.links.new(mul_v.outputs["Value"], cos_v.inputs[0])
    nt.links.new(mul_v.outputs["Value"], sin_v.inputs[0])

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(cos_u.outputs["Value"], comb.inputs["X"])
    nt.links.new(sin_u.outputs["Value"], comb.inputs["Y"])
    nt.links.new(cos_v.outputs["Value"], comb.inputs["Z"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.noise_dimensions = '4D'
    noise.inputs["Scale"].default_value = 2.6
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(comb.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(sin_v.outputs["Value"], noise.inputs["W"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.042, 0.025, 0.018, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.082, 0.052, 0.036, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.72
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    plane.data.materials.append(mat)

    bpy.context.scene.render.filepath = os.path.join(OUT_DIR, "bg_tile.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    print("=== Rendering 3D Historical Shisima Board ===")
    build_and_render_board()

    print("=== Rendering 3D Black Basalt Piece ===")
    build_and_render_piece(
        "piece_black.png",
        col_a=(0.028, 0.028, 0.032),
        col_b=(0.075, 0.072, 0.078),
        ring_col_a=(0.38, 0.27, 0.14),
        ring_col_b=(0.56, 0.42, 0.22),
        roughness=0.34,
        metallic_ring=0.65,
    )

    print("=== Rendering 3D Aged Ivory Piece ===")
    build_and_render_piece(
        "piece_cream.png",
        col_a=(0.82, 0.74, 0.58),
        col_b=(0.97, 0.92, 0.80),
        ring_col_a=(0.45, 0.30, 0.16),
        ring_col_b=(0.64, 0.46, 0.25),
        roughness=0.30,
        metallic_ring=0.35,
    )

    print("=== Rendering 3D Carved Wooden Button ===")
    build_and_render_button()

    print("=== Rendering 3D Seamless Tabletop Background ===")
    build_and_render_bg_tile()

    print("=== ALL 3D HISTORICAL ASSETS RENDERED SUCCESSFULLY ===")
