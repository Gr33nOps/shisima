#include "assets.h"
#include <string>

static Texture2D loadTextureFromPaths(const char* fileName) {
    const char* folders[] = { "assets/", "../assets/", "Shisima/assets/" };
    for (const char* folder : folders) {
        std::string fullPath = std::string(folder) + fileName;
        if (!FileExists(fullPath.c_str())) {
            continue;
        }
        Texture2D texture = LoadTexture(fullPath.c_str());
        if (texture.id != 0) {
            SetTextureFilter(texture, TEXTURE_FILTER_BILINEAR);
            return texture;
        }
    }
    return {};
}

static Sound loadSoundFromPaths(const char* fileName) {
    const char* folders[] = { "assets/sfx/", "../assets/sfx/", "Shisima/assets/sfx/" };
    for (const char* folder : folders) {
        std::string fullPath = std::string(folder) + fileName;
        if (!FileExists(fullPath.c_str())) {
            continue;
        }
        Sound sound = LoadSound(fullPath.c_str());
        if (sound.frameCount > 0) {
            return sound;
        }
    }
    return {};
}

static void unloadTextureIfValid(Texture2D& texture) {
    if (texture.id != 0) {
        UnloadTexture(texture);
        texture = {};
    }
}

static void unloadSoundIfValid(Sound& sound) {
    if (sound.frameCount > 0) {
        UnloadSound(sound);
        sound = {};
    }
}

void Assets::load() {
    board = loadTextureFromPaths("board.png");
    pieceBlack = loadTextureFromPaths("piece_black.png");
    pieceCream = loadTextureFromPaths("piece_cream.png");
    backgroundGame = loadTextureFromPaths("bg_table.png");
    backgroundMenu = loadTextureFromPaths("bg_menu.png");
    hudBar = loadTextureFromPaths("hud_bar.png");
    titleLogo = loadTextureFromPaths("title_logo.png");

    btnVsAI = loadTextureFromPaths("btn_vs_ai.png");
    btnLocal = loadTextureFromPaths("btn_local.png");
    btnMenu = loadTextureFromPaths("btn_menu.png");
    btnRestart = loadTextureFromPaths("btn_restart.png");
    btnPlayAgain = loadTextureFromPaths("btn_play_again.png");
    btnSoundOn = loadTextureFromPaths("btn_sound_on.png");
    btnSoundOff = loadTextureFromPaths("btn_sound_off.png");

    cardYou = loadTextureFromPaths("card_you.png");
    cardAI = loadTextureFromPaths("card_ai.png");
    cardP1 = loadTextureFromPaths("card_p1.png");
    cardP2 = loadTextureFromPaths("card_p2.png");

    turnYour = loadTextureFromPaths("turn_your.png");
    turnAI = loadTextureFromPaths("turn_ai.png");
    turnP1 = loadTextureFromPaths("turn_p1.png");
    turnP2 = loadTextureFromPaths("turn_p2.png");

    winYou = loadTextureFromPaths("win_you.png");
    winAI = loadTextureFromPaths("win_ai.png");
    winP1 = loadTextureFromPaths("win_p1.png");
    winP2 = loadTextureFromPaths("win_p2.png");
    winDraw = loadTextureFromPaths("win_draw.png");

    sfxClick = loadSoundFromPaths("click.wav");
    sfxSelect = loadSoundFromPaths("select.wav");
    sfxMove = loadSoundFromPaths("move.wav");
    sfxWin = loadSoundFromPaths("win.wav");
    sfxDraw = loadSoundFromPaths("draw.wav");
}

void Assets::unload() {
    unloadTextureIfValid(board);
    unloadTextureIfValid(pieceBlack);
    unloadTextureIfValid(pieceCream);
    unloadTextureIfValid(backgroundGame);
    unloadTextureIfValid(backgroundMenu);
    unloadTextureIfValid(hudBar);
    unloadTextureIfValid(titleLogo);

    unloadTextureIfValid(btnVsAI);
    unloadTextureIfValid(btnLocal);
    unloadTextureIfValid(btnMenu);
    unloadTextureIfValid(btnRestart);
    unloadTextureIfValid(btnPlayAgain);
    unloadTextureIfValid(btnSoundOn);
    unloadTextureIfValid(btnSoundOff);

    unloadTextureIfValid(cardYou);
    unloadTextureIfValid(cardAI);
    unloadTextureIfValid(cardP1);
    unloadTextureIfValid(cardP2);

    unloadTextureIfValid(turnYour);
    unloadTextureIfValid(turnAI);
    unloadTextureIfValid(turnP1);
    unloadTextureIfValid(turnP2);

    unloadTextureIfValid(winYou);
    unloadTextureIfValid(winAI);
    unloadTextureIfValid(winP1);
    unloadTextureIfValid(winP2);
    unloadTextureIfValid(winDraw);

    unloadSoundIfValid(sfxClick);
    unloadSoundIfValid(sfxSelect);
    unloadSoundIfValid(sfxMove);
    unloadSoundIfValid(sfxWin);
    unloadSoundIfValid(sfxDraw);
}
