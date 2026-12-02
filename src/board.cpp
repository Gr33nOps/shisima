#include "board.h"
#include <cmath>

Board::Board(Vector2 center, float radius)
    : center(center), radius(radius), pointRadius(24.0f) {}

Vector2 Board::point(int index) const {
    if (index == 8) {
        return center;
    }
    float angle = (float)index * (2.0f * PI / 8.0f) - PI / 2.0f;
    return {
        center.x + cosf(angle) * radius,
        center.y + sinf(angle) * radius
    };
}

std::vector<int> Board::neighbors(int index) const {
    std::vector<int> result;
    if (index == 8) {
        for (int i = 0; i < 8; i++) {
            result.push_back(i);
        }
        return result;
    }
    result.push_back(8);
    result.push_back((index + 7) % 8);
    result.push_back((index + 1) % 8);
    return result;
}

int Board::findPointAt(Vector2 mouse) const {
    float hitRadius = pointRadius + 16.0f;
    for (int i = 0; i < 9; i++) {
        Vector2 p = point(i);
        float dx = mouse.x - p.x;
        float dy = mouse.y - p.y;
        if (dx * dx + dy * dy <= hitRadius * hitRadius) {
            return i;
        }
    }
    return -1;
}

bool Board::checkWin(const int cells[9], int player) const {
    static const int lines[4][2] = { {0, 4}, {1, 5}, {2, 6}, {3, 7} };
    if (cells[8] != player) {
        return false;
    }
    for (int i = 0; i < 4; i++) {
        if (cells[lines[i][0]] == player && cells[lines[i][1]] == player) {
            return true;
        }
    }
    return false;
}

bool Board::hasLegalMove(const int cells[9], int player) const {
    for (int i = 0; i < 9; i++) {
        if (cells[i] != player) {
            continue;
        }
        for (int next : neighbors(i)) {
            if (cells[next] == -1) {
                return true;
            }
        }
    }
    return false;
}

void Board::drawFallback() const {
    DrawCircle((int)center.x, (int)center.y, radius, {184, 179, 166, 255});
    DrawCircleLines((int)center.x, (int)center.y, radius, {116, 63, 54, 255});

    for (int i = 0; i < 8; i++) {
        DrawLineEx(point(i), point((i + 1) % 8), 3.0f, {116, 63, 54, 255});
        DrawLineEx(center, point(i), 3.0f, {116, 63, 54, 255});
    }

    for (int i = 0; i < 9; i++) {
        Vector2 p = point(i);
        DrawCircle((int)p.x, (int)p.y, pointRadius * 0.5f, {200, 195, 185, 255});
    }
}
