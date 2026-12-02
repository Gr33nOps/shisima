#include "game.h"
#include <raylib.h>

static void loadWindowIcon() {
    const char* iconPaths[] = { "assets/icon.png", "../assets/icon.png", "Shisima/assets/icon.png" };
    for (const char* path : iconPaths) {
        if (FileExists(path)) {
            Image icon = LoadImage(path);
            if (icon.data != nullptr) {
                SetWindowIcon(icon);
                UnloadImage(icon);
                return;
            }
        }
    }
}

int main() {
    const int screenWidth = 1000;
    const int screenHeight = 750;

    SetConfigFlags(FLAG_MSAA_4X_HINT | FLAG_VSYNC_HINT);
    InitWindow(screenWidth, screenHeight, "SHISIMA");
    InitAudioDevice();
    SetTargetFPS(60);
    loadWindowIcon();

    Game game(screenWidth, screenHeight);
    game.init();

    while (!WindowShouldClose()) {
        game.update();
        game.draw();
    }

    CloseAudioDevice();
    CloseWindow();
    return 0;
}
