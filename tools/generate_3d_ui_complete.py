import bpy
import bmesh
import math
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(SCRIPT_DIR, "assets")
FONT_BOLD = os.path.join(OUT_DIR, "font_bold.ttf")
FONT_REG = os.path.join(OUT_DIR, "font_regular.ttf")
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render(res_x, res_y, samples=32):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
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


def setup_world(strength=0.65):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("UIWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.40, 0.31, 0.23, 1.0)
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_ortho_camera(ortho_scale, z=6.0):
    cam_data = bpy.data.cameras.new("OrthoCam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = ortho_scale
    cam_obj = bpy.data.objects.new("OrthoCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, 0.0, z)
    bpy.context.scene.camera = cam_obj


def add_lights(scale=2.0):
    key_data = bpy.data.lights.new("KeyLight", type='AREA')
    key_data.energy = 165.0 * scale * scale
    key_data.size = 2.6 * scale
    key_data.color = (1.0, 0.92, 0.78)
    key_obj = bpy.data.objects.new("KeyLight", key_data)
    bpy.context.collection.objects.link(key_obj)
    key_obj.location = (-2.0 * scale, 1.8 * scale, 3.6 * scale)
    key_obj.rotation_euler = (math.radians(28), math.radians(-28), 0.0)

    fill_data = bpy.data.lights.new("FillLight", type='AREA')
    fill_data.energy = 55.0 * scale * scale
    fill_data.size = 3.2 * scale
    fill_data.color = (0.86, 0.89, 0.97)
    fill_obj = bpy.data.objects.new("FillLight", fill_data)
    bpy.context.collection.objects.link(fill_obj)
    fill_obj.location = (2.4 * scale, -2.0 * scale, 3.2 * scale)
    fill_obj.rotation_euler = (math.radians(-26), math.radians(30), 0.0)

    rim_data = bpy.data.lights.new("RimLight", type='AREA')
    rim_data.energy = 50.0 * scale * scale
    rim_data.size = 1.8 * scale
    rim_data.color = (1.0, 0.95, 0.84)
    rim_obj = bpy.data.objects.new("RimLight", rim_data)
    bpy.context.collection.objects.link(rim_obj)
    rim_obj.location = (0.2 * scale, 2.6 * scale, 2.5 * scale)
    rim_obj.rotation_euler = (math.radians(44), math.radians(6), 0.0)


def add_shadow_catcher(z=0.0, size=20.0):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0.0, 0.0, z))
    bpy.context.active_object.is_shadow_catcher = True


def make_mat(name, col_a, col_b, roughness=0.42, noise_scale=6.0, bump_strength=0.08, metallic=0.0, stretch=(1.0, 1.0, 1.0)):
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
        "wood": make_mat("Wood", (0.14, 0.068, 0.040), (0.25, 0.125, 0.075), roughness=0.46, noise_scale=4.5, bump_strength=0.10, stretch=(0.5, 2.6, 1.0)),
        "wood_dark": make_mat("WoodDark", (0.095, 0.048, 0.030), (0.175, 0.090, 0.054), roughness=0.50, noise_scale=4.0, bump_strength=0.09, stretch=(0.5, 2.4, 1.0)),
        "bronze": make_mat("Bronze", (0.48, 0.34, 0.15), (0.76, 0.59, 0.30), roughness=0.33, noise_scale=9.0, bump_strength=0.05, metallic=0.76),
        "gold_text": make_mat("GoldText", (0.72, 0.56, 0.28), (0.98, 0.85, 0.52), roughness=0.25, noise_scale=7.0, bump_strength=0.03, metallic=0.72),
        "ivory_text": make_mat("IvoryText", (0.78, 0.70, 0.56), (0.95, 0.89, 0.76), roughness=0.34, noise_scale=6.0, bump_strength=0.03, metallic=0.10),
        "basalt": make_mat("Basalt", (0.028, 0.028, 0.032), (0.075, 0.072, 0.078), roughness=0.32, noise_scale=5.0, bump_strength=0.08),
        "ivory": make_mat("Ivory", (0.82, 0.74, 0.58), (0.97, 0.92, 0.80), roughness=0.30, noise_scale=5.0, bump_strength=0.08),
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


def add_3d_text(body, x, y, z, size, mat, bold=True, align_x='CENTER', spacing=1.08, extrude=0.035, bevel=0.011):
    fc = bpy.data.curves.new(type="FONT", name="Txt_" + body[:8])
    fc.body = body
    font_path = FONT_BOLD if bold else FONT_REG
    if os.path.exists(font_path):
        fc.font = bpy.data.fonts.load(font_path)
    fc.align_x = align_x
    fc.align_y = 'CENTER'
    fc.size = size
    fc.space_character = spacing
    fc.extrude = extrude
    fc.bevel_depth = bevel
    fc.bevel_resolution = 3

    obj = bpy.data.objects.new("TxtObj", fc)
    bpy.context.collection.objects.link(obj)
    obj.location = (x, y, z)
    obj.data.materials.append(mat)
    return obj


def add_plaque(width, height, mat_frame, mat_inner, rivets=True):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.08))
    frame = bpy.context.active_object
    frame.scale = (width, height, 0.16)
    bpy.ops.object.transform_apply(scale=True)
    add_bevel(frame, width=min(width, height) * 0.075, segments=4)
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
        rad = min(width, height) * 0.034
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=rad, location=(sx * rx, sy * ry, 0.162))
                s = bpy.context.active_object
                s.scale = (1.0, 1.0, 0.45)
                set_smooth(s)
                s.data.materials.append(mat_frame)


def add_divider_mesh(y, z, half_span, mat_bronze):
    for side in (-1.0, 1.0):
        bpy.ops.mesh.primitive_cone_add(
            vertices=28, radius1=0.045, radius2=0.006, depth=half_span,
            location=(side * (half_span * 0.5 + 0.34), y, z),
            rotation=(0.0, side * math.radians(90), 0.0),
        )
        bar = bpy.context.active_object
        bar.scale = (1.0, 1.0, 0.65)
        set_smooth(bar)
        bar.data.materials.append(mat_bronze)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.058, location=(side * 0.28, y, z + 0.005))
        bead = bpy.context.active_object
        bead.scale = (1.0, 1.0, 0.65)
        set_smooth(bead)
        bead.data.materials.append(mat_bronze)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.115, minor_radius=0.028, major_segments=40, minor_segments=14, location=(0.0, y, z + 0.01))
    ring = bpy.context.active_object
    set_smooth(ring)
    ring.data.materials.append(mat_bronze)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.042, location=(0.0, y, z + 0.01))
    dot = bpy.context.active_object
    dot.scale = (1.0, 1.0, 0.65)
    set_smooth(dot)
    dot.data.materials.append(mat_bronze)


def add_stone_token(x, y, z, radius, mat_body, mat_ring):
    mesh = bpy.data.meshes.new("TokenMesh")
    obj = bpy.data.objects.new("TokenObj", mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    segs = 64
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
    rings = []
    for r, hz in profile:
        if r <= 1e-5:
            rings.append([bm.verts.new((0.0, 0.0, hz))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), hz)) for i in range(segs)])
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        if len(r0) == 1:
            for i in range(segs): bm.faces.new((r0[0], r1[i], r1[(i + 1) % segs]))
        elif len(r1) == 1:
            for i in range(segs): bm.faces.new((r0[i], r0[(i + 1) % segs], r1[0]))
        else:
            for i in range(segs):
                ni = (i + 1) % segs
                bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(obj)
    obj.location = (x, y, z)
    obj.data.materials.append(mat_body)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.66 * radius, minor_radius=0.042 * radius, major_segments=48, minor_segments=12, location=(x, y, z + 0.385 * radius))
    ring = bpy.context.active_object
    ring.scale = (1.0, 1.0, 0.55)
    set_smooth(ring)
    ring.data.materials.append(mat_ring)


# 1. MENU HEADER (SHISIMA + Subtitle + Bronze Divider all in 3D!)
def render_menu_header():
    clear_scene()
    setup_render(920, 290, samples=40)
    setup_world()
    add_ortho_camera(ortho_scale=7.4, z=6.0)
    add_lights(scale=2.5)
    add_shadow_catcher(z=0.0, size=20.0)
    pal = make_palette()

    add_3d_text("SHISIMA", 0.0, 0.42, 0.12, 1.18, pal["gold_text"], bold=True, spacing=1.18, extrude=0.08, bevel=0.024)
    add_3d_text("TRADITIONAL KENYAN BOARD GAME", 0.0, -0.44, 0.08, 0.25, pal["ivory_text"], bold=False, spacing=1.16, extrude=0.025, bevel=0.007)
    add_divider_mesh(-0.88, 0.06, 2.0, pal["bronze"])

    bpy.context.scene.render.filepath = os.path.join(OUT_DIR, "menu_header.png")
    bpy.ops.render.render(write_still=True)


# 2. 3D BUTTONS WITH BUILT-IN SCULPTED GOLD TEXT
def render_button(filename, label, res_x, res_y, ortho_w, plaque_w, plaque_h, text_size):
    clear_scene()
    setup_render(res_x, res_y, samples=34)
    setup_world()
    add_ortho_camera(ortho_scale=ortho_w, z=6.0)
    add_lights(scale=ortho_w * 0.42)
    add_shadow_catcher(z=0.0, size=18.0)
    pal = make_palette()

    add_plaque(plaque_w, plaque_h, pal["bronze"], pal["wood"], rivets=True)
    add_3d_text(label, 0.0, 0.0, 0.195, text_size, pal["gold_text"], bold=True, spacing=1.10, extrude=0.030, bevel=0.010)

    bpy.context.scene.render.filepath = os.path.join(OUT_DIR, filename)
    bpy.ops.render.render(write_still=True)


# 3. 3D PLAYER CARDS WITH EMBEDDED 3D STONE PIECE + BUILT-IN 3D TEXT
def render_player_card(filename, title, subtitle, is_black):
    clear_scene()
    setup_render(460, 210, samples=34)
    setup_world()
    add_ortho_camera(ortho_scale=4.6, z=6.0)
    add_lights(scale=1.9)
    add_shadow_catcher(z=0.0, size=16.0)
    pal = make_palette()

    add_plaque(4.32, 1.82, pal["bronze"], pal["wood_dark"], rivets=True)
    add_stone_token(-1.26, 0.0, 0.175, 0.56, pal["basalt"] if is_black else pal["ivory"], pal["bronze"])

    add_3d_text(title, -0.45, 0.25, 0.195, 0.42, pal["gold_text"], bold=True, align_x='LEFT', spacing=1.06, extrude=0.025, bevel=0.008)
    add_3d_text(subtitle, -0.43, -0.28, 0.190, 0.25, pal["ivory_text"], bold=False, align_x='LEFT', spacing=1.14, extrude=0.018, bevel=0.006)

    bpy.context.scene.render.filepath = os.path.join(OUT_DIR, filename)
    bpy.ops.render.render(write_still=True)


# 4. 3D TOP HUD TURN BANNERS (PURE 3D SCULPTED TEXT, NO FLAT FONT!)
def render_turn_banner(filename, label, use_gold=True):
    clear_scene()
    setup_render(640, 120, samples=30)
    setup_world()
    add_ortho_camera(ortho_scale=6.4, z=6.0)
    add_lights(scale=2.2)
    add_shadow_catcher(z=0.0, size=18.0)
    pal = make_palette()

    mat = pal["gold_text"] if use_gold else pal["ivory_text"]
    add_3d_text(label, 0.0, 0.0, 0.10, 0.50, mat, bold=True, spacing=1.12, extrude=0.045, bevel=0.014)

    bpy.context.scene.render.filepath = os.path.join(OUT_DIR, filename)
    bpy.ops.render.render(write_still=True)


# 5. 3D VICTORY / DRAW CARVED PLAQUES WITH BUILT-IN 3D TEXT & DIVIDER
def render_victory_plaque(filename, title, subtitle):
    clear_scene()
    setup_render(780, 440, samples=36)
    setup_world()
    add_ortho_camera(ortho_scale=6.4, z=6.0)
    add_lights(scale=2.4)
    add_shadow_catcher(z=0.0, size=20.0)
    pal = make_palette()

    add_plaque(6.0, 3.30, pal["bronze"], pal["wood_dark"], rivets=True)
    add_3d_text(title, 0.0, 0.86, 0.20, 0.56, pal["gold_text"], bold=True, spacing=1.10, extrude=0.040, bevel=0.013)
    add_divider_mesh(0.32, 0.195, 1.55, pal["bronze"])
    add_3d_text(subtitle, 0.0, -0.10, 0.195, 0.24, pal["ivory_text"], bold=False, spacing=1.14, extrude=0.022, bevel=0.007)

    bpy.context.scene.render.filepath = os.path.join(OUT_DIR, filename)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    print("=== 1/15 Menu Header ===")
    render_menu_header()

    print("=== 2/15 Play vs AI Button ===")
    render_button("btn_vs_ai.png", "PLAY VS AI", 640, 148, 5.2, 4.90, 1.06, 0.42)
    print("=== 3/15 Local 2 Players Button ===")
    render_button("btn_local.png", "LOCAL 2 PLAYERS", 640, 148, 5.2, 4.90, 1.06, 0.36)
    print("=== 4/15 Menu Button ===")
    render_button("btn_menu.png", "MENU", 360, 128, 3.4, 3.16, 1.04, 0.42)
    print("=== 5/15 Restart Button ===")
    render_button("btn_restart.png", "RESTART", 360, 128, 3.4, 3.16, 1.04, 0.35)
    print("=== 6/15 Play Again Button ===")
    render_button("btn_play_again.png", "PLAY AGAIN", 520, 140, 4.6, 4.34, 1.08, 0.39)

    print("=== 7-10/15 Player Cards ===")
    render_player_card("card_you.png", "YOU", "BASALT", True)
    render_player_card("card_ai.png", "COMPUTER", "IVORY", False)
    render_player_card("card_p1.png", "PLAYER 1", "BASALT", True)
    render_player_card("card_p2.png", "PLAYER 2", "IVORY", False)

    print("=== 11-14/15 Turn Banners ===")
    render_turn_banner("turn_your.png", "YOUR TURN", True)
    render_turn_banner("turn_ai.png", "COMPUTER TURN", False)
    render_turn_banner("turn_p1.png", "PLAYER 1 TURN", True)
    render_turn_banner("turn_p2.png", "PLAYER 2 TURN", True)

    print("=== 15-19 Victory/Draw Plaques ===")
    render_victory_plaque("win_you.png", "YOU WIN!", "THREE IN A ROW")
    render_victory_plaque("win_ai.png", "COMPUTER WINS", "THREE IN A ROW")
    render_victory_plaque("win_p1.png", "PLAYER 1 WINS!", "THREE IN A ROW")
    render_victory_plaque("win_p2.png", "PLAYER 2 WINS!", "THREE IN A ROW")
    render_victory_plaque("win_draw.png", "DRAW GAME", "THREEFOLD REPETITION")

    print("=== ALL 3D TEXT-BAKED UI ASSETS COMPLETE ===")
