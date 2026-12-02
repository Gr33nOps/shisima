#pragma once

#include <raylib.h>

struct Assets {
    Texture2D board = {};
    Texture2D pieceBlack = {};
    Texture2D pieceCream = {};
    Texture2D backgroundGame = {};
    Texture2D backgroundMenu = {};
    Texture2D hudBar = {};
    Texture2D titleLogo = {};

    Texture2D btnVsAI = {};
    Texture2D btnLocal = {};
    Texture2D btnMenu = {};
    Texture2D btnRestart = {};
    Texture2D btnPlayAgain = {};
    Texture2D btnSoundOn = {};
    Texture2D btnSoundOff = {};

    Texture2D cardYou = {};
    Texture2D cardAI = {};
    Texture2D cardP1 = {};
    Texture2D cardP2 = {};

    Texture2D turnYour = {};
    Texture2D turnAI = {};
    Texture2D turnP1 = {};
    Texture2D turnP2 = {};

    Texture2D winYou = {};
    Texture2D winAI = {};
    Texture2D winP1 = {};
    Texture2D winP2 = {};
    Texture2D winDraw = {};

    Sound sfxClick = {};
    Sound sfxSelect = {};
    Sound sfxMove = {};
    Sound sfxWin = {};
    Sound sfxDraw = {};

    void load();
    void unload();
};
