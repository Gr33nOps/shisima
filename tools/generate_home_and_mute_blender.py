import bpy
import bmesh
import math
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(SCRIPT_DIR, "assets")
FONT_BOLD = os.path.join(OUT_DIR, "font_bold.ttf")
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render(res_x, res_y, transparent=True, samples=36):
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

    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - Punchy'
    except Exception:
        pass
    scene.view_settings.exposure = 0.10


def setup_world(strength=0.55):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("SceneWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.36, 0.27, 0.20, 1.0)
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def make_mat(name, col_a, col_b, roughness=0.45, noise_scale=6.0, bump_strength=0.08, metallic=0.0, stretch=(1.0, 1.0, 1.0)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = stretch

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

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n1.inputs["Vector"])
    nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_palette():
    return {
        "stone": make_mat("Stone", (0.56, 0.46, 0.34), (0.76, 0.67, 0.52), roughness=0.66, noise_scale=5.0, bump_strength=0.12),
        "wood": make_mat("Wood", (0.14, 0.068, 0.040), (0.25, 0.125, 0.075), roughness=0.46, noise_scale=4.5, bump_strength=0.10, stretch=(0.5, 2.5, 1.0)),
        "wood_dark": make_mat("WoodDark", (0.085, 0.042, 0.026), (0.16, 0.082, 0.048), roughness=0.52, noise_scale=3.8, bump_strength=0.10, stretch=(0.45, 2.6, 1.0)),
        "bronze": make_mat("Bronze", (0.48, 0.34, 0.15), (0.76, 0.59, 0.30), roughness=0.33, noise_scale=9.0, bump_strength=0.05, metallic=0.78),
        "gold_text": make_mat("GoldText", (0.72, 0.56, 0.28), (0.98, 0.85, 0.52), roughness=0.25, noise_scale=7.0, bump_strength=0.03, metallic=0.72),
        "basalt": make_mat("Basalt", (0.028, 0.028, 0.032), (0.075, 0.072, 0.078), roughness=0.30, noise_scale=5.0, bump_strength=0.08),
        "ivory": make_mat("Ivory", (0.82, 0.74, 0.58), (0.97, 0.92, 0.80), roughness=0.28, noise_scale=5.0, bump_strength=0.08),
    }


def set_smooth(obj):
    if obj.type == 'MESH':
        for poly in obj.data.polygons:
            poly.use_smooth = True


def add_bevel(obj, width=0.06, segments=4):
    mod = obj.modifiers.new("Bevel", type='BEVEL')
    mod.width = width
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    mod.angle_limit = math.radians(30)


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
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / segments), r * math.sin(2 * math.pi * i / segments), z)) for i in range(segments)])
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        if len(r0) == 1:
            for i in range(segments): bm.faces.new((r0[0], r1[i], r1[(i + 1) % segments]))
        elif len(r1) == 1:
            for i in range(segments): bm.faces.new((r0[i], r0[(i + 1) % segments], r1[0]))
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


def add_stone_token(x, y, z, radius, mat_body, mat_ring):
    profile = [
        (0.0, 0.0),
        (0.88 * radius, 0.0),
        (0.98 * radius, 0.09 * radius),
        (1.00 * radius, 0.20 * radius),
        (0.96 * radius, 0.30 * radius),
        (0.84 * radius, 0.38 * radius),
        (0.66 * radius, 0.39 * radius),
        (0.50 * radius, 0.35 * radius),
        (0.0, 0.34 * radius),
    ]
    obj = create_lathe("Token", profile, segments=64, mat=mat_body)
    obj.location = (x, y, z)
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.66 * radius, minor_radius=0.042 * radius,
        major_segments=48, minor_segments=12, location=(x, y, z + 0.385 * radius)
    )
    ring = bpy.context.active_object
    ring.scale = (1.0, 1.0, 0.55)
    set_smooth(ring)
    ring.data.materials.append(mat_ring)


def add_ortho_camera(ortho_scale, z=6.0):
    cam_data = bpy.data.cameras.new("OrthoCam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = ortho_scale
    cam_obj = bpy.data.objects.new("OrthoCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, 0.0, z)
    bpy.context.scene.camera = cam_obj


def add_ui_lights(scale=2.0):
    key_data = bpy.data.lights.new("Key", type='AREA')
    key_data.energy = 165.0 * scale * scale
    key_data.size = 2.6 * scale
    key_data.color = (1.0, 0.92, 0.78)
    key_obj = bpy.data.objects.new("Key", key_data)
    bpy.context.collection.objects.link(key_obj)
    key_obj.location = (-2.0 * scale, 1.8 * scale, 3.6 * scale)
    key_obj.rotation_euler = (math.radians(28), math.radians(-28), 0.0)

    fill_data = bpy.data.lights.new("Fill", type='AREA')
    fill_data.energy = 55.0 * scale * scale
    fill_data.size = 3.2 * scale
    fill_data.color = (0.86, 0.89, 0.97)
    fill_obj = bpy.data.objects.new("Fill", fill_data)
    bpy.context.collection.objects.link(fill_obj)
    fill_obj.location = (2.4 * scale, -2.0 * scale, 3.2 * scale)
    fill_obj.rotation_euler = (math.radians(-26), math.radians(30), 0.0)


def add_plaque(width, height, mat_frame, mat_inner, rivets=True):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.08))
    frame = bpy.context.active_object
    frame.scale = (width, height, 0.16)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(frame, width=min(width, height) * 0.08, segments=4)
    set_smooth(frame)
    frame.data.materials.append(mat_frame)

    border = min(width, height) * 0.16
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.105))
    inner = bpy.context.active_object
    inner.scale = (width - border, height - border, 0.14)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(inner, width=min(width, height) * 0.04, segments=3)
    set_smooth(inner)
    inner.data.materials.append(mat_inner)

    if rivets:
        rx = (width - border * 0.52) * 0.5
        ry = (height - border * 0.52) * 0.5
        rad = min(width, height) * 0.036
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=rad, location=(sx * rx, sy * ry, 0.162))
                s = bpy.context.active_object
                s.scale = (1.0, 1.0, 0.45)
                set_smooth(s)
                s.data.materials.append(mat_frame)


# =============================================================================
# 1. ATMOSPHERIC 3D HOME SCREEN BACKGROUND (1000x750)
#    Angled tabletop view with the real 3D Shisima board & scattered stones!
# =============================================================================
def render_home_background():
    clear_scene()
    setup_render(1000, 750, transparent=False, samples=48)
    setup_world(strength=0.14)
    pal = make_palette()

    # Perspective camera looking gently down across the historical wooden table
    cam_data = bpy.data.cameras.new("HomeCam")
    cam_data.lens = 42.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = 5.4
    cam_data.dof.aperture_fstop = 4.5
    cam_obj = bpy.data.objects.new("HomeCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -4.3, 3.15)
    cam_obj.rotation_euler = (math.radians(53), 0.0, 0.0)
    bpy.context.scene.camera = cam_obj

    # Moody warm candlelight/museum spotlight grazing across the board
    spot_data = bpy.data.lights.new("HeroSpot", type='SPOT')
    spot_data.energy = 1100.0
    spot_data.spot_size = math.radians(72)
    spot_data.spot_blend = 0.75
    spot_data.shadow_soft_size = 0.75
    spot_data.color = (1.0, 0.85, 0.64)
    spot_obj = bpy.data.objects.new("HeroSpot", spot_data)
    bpy.context.collection.objects.link(spot_obj)
    spot_obj.location = (-3.2, -1.8, 3.4)
    spot_obj.rotation_euler = (math.radians(40), math.radians(-38), 0.0)

    # Subtle cool rim from back-right
    rim_data = bpy.data.lights.new("Rim", type='AREA')
    rim_data.energy = 160.0
    rim_data.size = 3.5
    rim_data.color = (0.80, 0.86, 1.0)
    rim_obj = bpy.data.objects.new("Rim", rim_data)
    bpy.context.collection.objects.link(rim_obj)
    rim_obj.location = (3.4, 2.2, 2.4)
    rim_obj.rotation_euler = (math.radians(-42), math.radians(40), 0.0)

    # Large aged wooden tabletop
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 0.0, 0.0))
    table = bpy.context.active_object
    table.data.materials.append(pal["wood_dark"])

    # Place the 3D Shisima board off-center in the lower-left/foreground for a dramatic composition
    bx, by = -1.65, -0.55
    slab = create_lathe("HomeSlab", [(0.0, 0.0), (1.42, 0.0), (1.44, 0.12), (0.0, 0.12)], segments=96, mat=pal["stone"])
    slab.location = (bx, by, 0.0)
    rim = create_lathe("HomeRim", [
        (1.40, 0.0), (1.56, 0.0), (1.58, 0.05), (1.58, 0.14),
        (1.53, 0.19), (1.47, 0.20), (1.41, 0.17), (1.40, 0.12), (1.40, 0.0)
    ], segments=96, mat=pal["wood"])
    rim.location = (bx, by, 0.0)

    bpy.ops.mesh.primitive_torus_add(major_radius=1.49, minor_radius=0.018, major_segments=96, minor_segments=14, location=(bx, by, 0.195))
    t = bpy.context.active_object; set_smooth(t); t.data.materials.append(pal["bronze"])

    r_node = 1.15
    pts = [(bx + r_node * math.cos(i * math.pi / 4.0), by + r_node * math.sin(i * math.pi / 4.0)) for i in range(8)]
    for i in range(8):
        for p1, p2 in ((pts[i], pts[(i + 1) % 8]), ((bx, by), pts[i])):
            dx, dy = p2[0] - p1[0], p2[1] - p1[1]
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=((p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5, 0.128))
            b = bpy.context.active_object
            b.scale = (math.hypot(dx, dy), 0.045, 0.020)
            b.rotation_euler = (0.0, 0.0, math.atan2(dy, dx))
            bpy.ops.object.transform_apply(scale=True)
            set_smooth(b)
            b.data.materials.append(pal["wood"])

    bpy.ops.mesh.primitive_torus_add(major_radius=0.14, minor_radius=0.025, major_segments=48, minor_segments=12, location=(bx, by, 0.14))
    cr = bpy.context.active_object; set_smooth(cr); cr.data.materials.append(pal["bronze"])

    # Stones placed artfully on the board + scattered loosely on the right side of the table
    add_stone_token(pts[1][0], pts[1][1], 0.12, 0.22, pal["basalt"], pal["bronze"])
    add_stone_token(pts[2][0], pts[2][1], 0.12, 0.22, pal["basalt"], pal["bronze"])
    add_stone_token(bx, by, 0.12, 0.22, pal["ivory"], pal["bronze"])
    add_stone_token(pts[5][0], pts[5][1], 0.12, 0.22, pal["ivory"], pal["bronze"])

    # Scattered atmospheric stones on the right/foreground edge
    add_stone_token(1.85, -1.45, 0.0, 0.23, pal["ivory"], pal["bronze"])
    add_stone_token(2.38, -1.05, 0.0, 0.23, pal["basalt"], pal["bronze"])
    add_stone_token(2.15, -1.95, 0.0, 0.23, pal["basalt"], pal["bronze"])
    add_stone_token(1.45, -2.10, 0.0, 0.23, pal["ivory"], pal["bronze"])

    bpy.context.scene.render.filepath = os.path.join(OUT_DIR, "bg_menu.png")
    bpy.ops.render.render(write_still=True)


# =============================================================================
# 2. 3D MUTE / SOUND TOGGLE BUTTONS (160x160)
# =============================================================================
def render_sound_button(filename, muted=False):
    clear_scene()
    setup_render(160, 160, transparent=True, samples=36)
    setup_world(strength=0.65)
    add_ortho_camera(ortho_scale=2.2, z=5.0)
    add_ui_lights(scale=1.2)
    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0.0, 0.0, 0.0))
    bpy.context.active_object.is_shadow_catcher = True
    pal = make_palette()

    add_plaque(1.92, 1.92, pal["bronze"], pal["wood"], rivets=True)

    # 3D sculpted speaker icon in antique gold
    z = 0.20
    # Speaker back box
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.34, 0.0, z))
    box = bpy.context.active_object
    box.scale = (0.28, 0.34, 0.09)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(box, width=0.025, segments=3)
    set_smooth(box)
    box.data.materials.append(pal["gold_text"])

    # Speaker cone (clean 3D extruded trapezoid via bmesh)
    mesh = bpy.data.meshes.new("SpeakerConeMesh")
    cone = bpy.data.objects.new("SpeakerCone", mesh)
    bpy.context.collection.objects.link(cone)
    bm = bmesh.new()
    h = 0.045
    v_bot = [
        bm.verts.new((-0.24, -0.17, z - h)),
        bm.verts.new(( 0.06, -0.42, z - h)),
        bm.verts.new(( 0.06,  0.42, z - h)),
        bm.verts.new((-0.24,  0.17, z - h)),
    ]
    v_top = [
        bm.verts.new((-0.24, -0.17, z + h)),
        bm.verts.new(( 0.06, -0.42, z + h)),
        bm.verts.new(( 0.06,  0.42, z + h)),
        bm.verts.new((-0.24,  0.17, z + h)),
    ]
    bm.faces.new(list(reversed(v_bot)))
    bm.faces.new(v_top)
    for i in range(4):
        ni = (i + 1) % 4
        bm.faces.new((v_bot[i], v_bot[ni], v_top[ni], v_top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    add_bevel(cone, width=0.02, segments=3)
    set_smooth(cone)
    cone.data.materials.append(pal["gold_text"])

    if not muted:
        # Two curved 3D sound wave arcs
        for r, w in ((0.30, 0.036), (0.50, 0.036)):
            curve_data = bpy.data.curves.new("WaveArc", type='CURVE')
            curve_data.dimensions = '3D'
            curve_data.bevel_depth = w
            curve_data.bevel_resolution = 4
            spline = curve_data.splines.new('POLY')
            pts_n = 18
            spline.points.add(pts_n - 1)
            for i in range(pts_n):
                ang = math.radians(-48 + 96 * (i / (pts_n - 1)))
                spline.points[i].co = (0.10 + r * math.cos(ang), r * math.sin(ang), z, 1.0)
            arc = bpy.data.objects.new("WaveObj", curve_data)
            bpy.context.collection.objects.link(arc)
            arc.data.materials.append(pal["gold_text"])
    else:
        # Clean 3D diagonal mute slash
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.05, 0.0, z + 0.06))
        slash = bpy.context.active_object
        slash.scale = (1.12, 0.11, 0.08)
        slash.rotation_euler = (0.0, 0.0, math.radians(-45))
        bpy.ops.object.transform_apply(scale=True)
        add_bevel(slash, width=0.02, segments=3)
        set_smooth(slash)
        slash.data.materials.append(pal["ivory"])

    bpy.context.scene.render.filepath = os.path.join(OUT_DIR, filename)
    bpy.ops.render.render(write_still=True)


# =============================================================================
# 3. CLEAN VICTORY / DRAW PLAQUES (NO DIVIDER, NO SUBTITLE, TO THE POINT!)
# =============================================================================
def render_clean_win_plaque(filename, title):
    clear_scene()
    setup_render(740, 380, transparent=True, samples=34)
    setup_world(strength=0.65)
    add_ortho_camera(ortho_scale=6.2, z=6.0)
    add_ui_lights(scale=2.4)
    bpy.ops.mesh.primitive_plane_add(size=20.0, location=(0.0, 0.0, 0.0))
    bpy.context.active_object.is_shadow_catcher = True
    pal = make_palette()

    add_plaque(5.80, 2.95, pal["bronze"], pal["wood_dark"], rivets=True)

    fc = bpy.data.curves.new(type="FONT", name="WinTxt")
    fc.body = title
    if os.path.exists(FONT_BOLD):
        fc.font = bpy.data.fonts.load(FONT_BOLD)
    fc.align_x = 'CENTER'
    fc.align_y = 'CENTER'
    fc.size = 0.62 if len(title) <= 10 else 0.50
    fc.space_character = 1.10
    fc.extrude = 0.042
    fc.bevel_depth = 0.014
    fc.bevel_resolution = 3
    obj = bpy.data.objects.new("WinTxtObj", fc)
    bpy.context.collection.objects.link(obj)
    obj.location = (0.0, 0.56, 0.20)
    obj.data.materials.append(pal["gold_text"])

    bpy.context.scene.render.filepath = os.path.join(OUT_DIR, filename)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    print("=== Rendering 3D Home Screen Background ===")
    render_home_background()

    print("=== Rendering 3D Sound On / Mute Buttons ===")
    render_sound_button("btn_sound_on.png", muted=False)
    render_sound_button("btn_sound_off.png", muted=True)

    print("=== Rendering Clean Victory Plaques (No Divider / No Subtitle) ===")
    render_clean_win_plaque("win_you.png", "YOU WIN!")
    render_clean_win_plaque("win_ai.png", "COMPUTER WINS")
    render_clean_win_plaque("win_p1.png", "PLAYER 1 WINS!")
    render_clean_win_plaque("win_p2.png", "PLAYER 2 WINS!")
    render_clean_win_plaque("win_draw.png", "DRAW")

    print("=== ALL NEW 3D ASSETS RENDERED ===")
