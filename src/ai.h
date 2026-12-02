#pragma once

#include <map>
#include <string>
#include <utility>
#include "board.h"

namespace AI {
    std::pair<int, int> findBestMove(
        const Board& board,
        int cells[9],
        int aiPlayer,
        const std::map<std::string, int>& positionCounts
    );
}
