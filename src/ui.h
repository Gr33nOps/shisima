#pragma once

#include <raylib.h>

struct Button {
    Rectangle rect = {};
    bool hovered = false;

    void update(Vector2 mouse);
    bool isClicked(Vector2 mouse) const;
    void draw(Texture2D texture) const;
};

namespace UI {
    void drawTextureFitted(Texture2D texture, Rectangle dest, Color tint = WHITE);
}
