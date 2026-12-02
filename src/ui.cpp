#include "ui.h"

void Button::update(Vector2 mouse) {
    hovered = CheckCollisionPointRec(mouse, rect);
}

bool Button::isClicked(Vector2 mouse) const {
    return IsMouseButtonPressed(MOUSE_LEFT_BUTTON) && CheckCollisionPointRec(mouse, rect);
}

void Button::draw(Texture2D texture) const {
    if (texture.id == 0) {
        return;
    }
    Rectangle dest = rect;
    Color tint = WHITE;
    if (hovered) {
        dest.x -= 3.0f;
        dest.y -= 2.0f;
        dest.width += 6.0f;
        dest.height += 4.0f;
        tint = {255, 240, 215, 255};
    }
    UI::drawTextureFitted(texture, dest, tint);
}

void UI::drawTextureFitted(Texture2D texture, Rectangle dest, Color tint) {
    if (texture.id == 0) {
        return;
    }
    Rectangle src = {0.0f, 0.0f, (float)texture.width, (float)texture.height};
    DrawTexturePro(texture, src, dest, {0.0f, 0.0f}, 0.0f, tint);
}
