#pragma once

#include <raylib.h>
#include <vector>

class Board {
public:
    Board(Vector2 center, float radius);

    Vector2 point(int index) const;
    std::vector<int> neighbors(int index) const;
    int findPointAt(Vector2 mouse) const;
    bool checkWin(const int cells[9], int player) const;
    bool hasLegalMove(const int cells[9], int player) const;
    void drawFallback() const;

    Vector2 center;
    float radius;
    float pointRadius;
};
