import math
import os
from PIL import Image, ImageDraw, ImageEnhance

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
MEDIA = os.path.join(ROOT, "media")
os.makedirs(MEDIA, exist_ok=True)

W, H = 1000, 750
CX, CY = W * 0.5, H * 0.5 + 45.0
R = 220.0
NODE_RATIO = 368.0 / 1024.0
PIECE_SZ = 78


def load(name, size=None):
    im = Image.open(os.path.join(ASSETS, name)).convert("RGBA")
    if size:
        im = im.resize(size, Image.Resampling.LANCZOS)
    return im


def point_pos(idx):
    if idx == 8:
        return (CX, CY)
    a = idx * (2.0 * math.pi / 8.0) - math.pi / 2.0
    return (CX + math.cos(a) * R, CY + math.sin(a) * R)


def paste(canvas, im, x, y):
    canvas.alpha_composite(im, (int(round(x)), int(round(y))))


def main():
    bg_menu = load("bg_menu.png", (W, H))
    bg_table = load("bg_table.png", (W, H))
    board_sz = int(round(R / NODE_RATIO))
    board_im = load("board.png", (board_sz, board_sz))
    p_black = load("piece_black.png", (PIECE_SZ, PIECE_SZ))
    p_cream = load("piece_cream.png", (PIECE_SZ, PIECE_SZ))
    hud_bar = load("hud_bar.png", (W, 90))
    title_logo = load("title_logo.png", (460, 110))
    btn_vs_ai = load("btn_vs_ai.png", (370, 86))
    btn_vs_ai_hov = ImageEnhance.Brightness(btn_vs_ai).enhance(1.14)
    btn_local = load("btn_local.png", (370, 86))
    btn_menu = load("btn_menu.png", (152, 54))
    btn_restart = load("btn_restart.png", (152, 54))
    btn_sound = load("btn_sound_on.png", (54, 54))
    btn_play_again = load("btn_play_again.png", (264, 72))
    card_you = load("card_you.png", (184, 84))
    card_you_dim = ImageEnhance.Brightness(card_you).enhance(0.68)
    card_ai = load("card_ai.png", (184, 84))
    card_ai_dim = ImageEnhance.Brightness(card_ai).enhance(0.68)
    turn_your = load("turn_your.png", (340, 64))
    turn_ai = load("turn_ai.png", (340, 64))
    win_you = load("win_you.png", (520, 268))

    frames = []
    durations = []

    def add_frame(im, ms=60):
        small = im.convert("RGB").resize((640, 480), Image.Resampling.LANCZOS).quantize(colors=128, method=Image.Quantize.MEDIANCUT)
        frames.append(small)
        durations.append(ms)

    # 1. Home screen
    menu_base = bg_menu.copy()
    paste(menu_base, title_logo, 710 - 230, 152)
    paste(menu_base, btn_vs_ai, 710 - 185, 310)
    paste(menu_base, btn_local, 710 - 185, 420)
    paste(menu_base, btn_sound, W - 74, 15)
    add_frame(menu_base, ms=1100)

    menu_hov = bg_menu.copy()
    paste(menu_hov, title_logo, 710 - 230, 152)
    paste(menu_hov, btn_vs_ai_hov, 710 - 185, 310)
    paste(menu_hov, btn_local, 710 - 185, 420)
    paste(menu_hov, btn_sound, W - 74, 15)
    add_frame(menu_hov, ms=450)

    # 2. Gameplay helper
    def render_board(cells, turn, selected=-1, legals=(), anim=None, win_line=None, show_win=False):
        frame = bg_table.copy()
        paste(frame, board_im, CX - board_sz / 2, CY - board_sz / 2)

        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        if selected != -1:
            px, py = point_pos(selected)
            d.ellipse((px - 37, py - 37, px + 37, py + 37), outline=(248, 204, 102, 245), width=5)

        for m in legals:
            px, py = point_pos(m)
            d.ellipse((px - 18, py - 18, px + 18, py + 18), fill=(96, 210, 132, 85), outline=(96, 210, 132, 220), width=4)
            d.ellipse((px - 6, py - 6, px + 6, py + 6), fill=(96, 210, 132, 230))

        frame = Image.alpha_composite(frame, ov)

        for i in range(9):
            if cells[i] == -1:
                continue
            if anim and i == anim[1]:
                continue
            px, py = point_pos(i)
            paste(frame, p_black if cells[i] == 0 else p_cream, px - PIECE_SZ / 2, py - PIECE_SZ / 2)

        if anim:
            f_idx, t_idx, pl, prog = anim
            ax, ay = point_pos(f_idx)
            bx, by = point_pos(t_idx)
            e = prog * prog * (3.0 - 2.0 * prog)
            px, py = ax + (bx - ax) * e, ay + (by - ay) * e
            paste(frame, p_black if pl == 0 else p_cream, px - PIECE_SZ / 2, py - PIECE_SZ / 2)

        paste(frame, hud_bar, 0, 0)
        paste(frame, btn_menu, 20, 15)
        paste(frame, btn_restart, W - 244, 15)
        paste(frame, btn_sound, W - 74, 15)

        if not show_win:
            paste(frame, turn_your if turn == 0 else turn_ai, W * 0.5 - 170, 10)

        paste(frame, card_you if (turn == 0 and not show_win) else card_you_dim, 20, 114)
        paste(frame, card_ai if (turn == 1 and not show_win) else card_ai_dim, W - 204, 114)

        if win_line:
            ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d2 = ImageDraw.Draw(ov2)
            pa, pb = point_pos(win_line[0]), point_pos(win_line[1])
            d2.line([pa, pb], fill=(248, 204, 102, 190), width=10)
            d2.line([pa, pb], fill=(255, 245, 200, 245), width=4)
            frame = Image.alpha_composite(frame, ov2)

        if show_win:
            dim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(dim).rectangle((0, 86, W, H), fill=(0, 0, 0, 125))
            frame = Image.alpha_composite(frame, dim)
            ptop = H * 0.5 - 134 + 22
            paste(frame, win_you, W * 0.5 - 260, ptop)
            paste(frame, btn_play_again, W * 0.5 - 132, ptop + 166)

        return frame

    # Script a real valid Shisima game ending in a clean 3-in-a-row win (0-8-4)
    cells = [-1] * 9
    cells[7] = 0; cells[0] = 0; cells[1] = 0
    cells[3] = 1; cells[4] = 1; cells[5] = 1

    add_frame(render_board(cells, 0), ms=700)

    moves = [
        (0, 1, 2, [2, 8]),
        (1, 3, 8, []),
        (0, 2, 3, [1, 3]),
        (1, 8, 6, []),
        (0, 0, 8, [1, 8]),
    ]

    for pl, f_idx, t_idx, legals in moves:
        if pl == 0:
            add_frame(render_board(cells, pl, selected=f_idx, legals=legals), ms=420)
        else:
            add_frame(render_board(cells, pl), ms=320)

        cells[t_idx] = cells[f_idx]
        cells[f_idx] = -1
        for step in range(1, 7):
            add_frame(render_board(cells, pl, anim=(f_idx, t_idx, pl, step / 6.0)), ms=45)
        add_frame(render_board(cells, 1 - pl), ms=320)

    add_frame(render_board(cells, 0, win_line=(3, 7), show_win=False), ms=550)
    add_frame(render_board(cells, 0, win_line=(3, 7), show_win=True), ms=1800)

    out_path = os.path.join(MEDIA, "gameplay.gif")
    frames[0].save(
        out_path,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )
    print(f"Saved {out_path} ({len(frames)} frames, {os.path.getsize(out_path) // 1024} KB)")


if __name__ == "__main__":
    main()
