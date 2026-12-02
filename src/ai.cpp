#include "ai.h"
#include <algorithm>

static std::string makePositionKey(const int cells[9], int nextPlayer) {
    std::string key;
    key.reserve(10);
    for (int i = 0; i < 9; i++) {
        key += (char)('0' + (cells[i] + 1));
    }
    key += (char)('0' + nextPlayer);
    return key;
}

static int evaluateBoard(const int cells[9]) {
    static const int lines[4][2] = { {0, 4}, {1, 5}, {2, 6}, {3, 7} };
    int score = 0;

    if (cells[8] == 1) score += 60;
    else if (cells[8] == 0) score -= 60;

    for (int i = 0; i < 4; i++) {
        int a = lines[i][0];
        int b = lines[i][1];
        int aiCount = (cells[a] == 1) + (cells[8] == 1) + (cells[b] == 1);
        int humanCount = (cells[a] == 0) + (cells[8] == 0) + (cells[b] == 0);
        if (aiCount == 2 && humanCount == 0) score += 25;
        if (humanCount == 2 && aiCount == 0) score -= 25;
    }

    return score;
}

static int minimax(const Board& board, int cells[9], int depth, int player, int alpha, int beta) {
    if (board.checkWin(cells, 1)) return 10000 + depth;
    if (board.checkWin(cells, 0)) return -10000 - depth;
    if (depth == 0) return evaluateBoard(cells);

    bool maximize = (player == 1);
    int best = maximize ? -1000000 : 1000000;
    bool foundMove = false;

    for (int from = 0; from < 9; from++) {
        if (cells[from] != player) continue;
        for (int to : board.neighbors(from)) {
            if (cells[to] != -1) continue;
            foundMove = true;

            cells[from] = -1;
            cells[to] = player;
            int value = minimax(board, cells, depth - 1, 1 - player, alpha, beta);
            cells[to] = -1;
            cells[from] = player;

            if (maximize) {
                best = std::max(best, value);
                alpha = std::max(alpha, best);
            } else {
                best = std::min(best, value);
                beta = std::min(beta, best);
            }

            if (beta <= alpha) {
                return best;
            }
        }
    }

    if (!foundMove) {
        return maximize ? (-10000 - depth) : (10000 + depth);
    }
    return best;
}

std::pair<int, int> AI::findBestMove(
    const Board& board,
    int cells[9],
    int aiPlayer,
    const std::map<std::string, int>& positionCounts
) {
    int bestScore = (aiPlayer == 1) ? -1000000 : 1000000;
    std::pair<int, int> bestMove = {-1, -1};

    for (int from = 0; from < 9; from++) {
        if (cells[from] != aiPlayer) continue;
        for (int to : board.neighbors(from)) {
            if (cells[to] != -1) continue;

            cells[from] = -1;
            cells[to] = aiPlayer;

            int score = 0;
            if (board.checkWin(cells, aiPlayer)) {
                score = (aiPlayer == 1) ? 100000 : -100000;
            } else {
                score = minimax(board, cells, 5, 1 - aiPlayer, -1000000, 1000000);
                std::string key = makePositionKey(cells, 1 - aiPlayer);
                auto it = positionCounts.find(key);
                if (it != positionCounts.end() && it->second >= 2) {
                    score = 0;
                }
            }

            cells[to] = -1;
            cells[from] = aiPlayer;

            bool isBetter = (aiPlayer == 1) ? (score > bestScore) : (score < bestScore);
            if (isBetter) {
                bestScore = score;
                bestMove = {from, to};
            }
        }
    }

    return bestMove;
}
