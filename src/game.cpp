#include "game.h"
#include "ai.h"

#include <algorithm>
#include <cmath>

static const Color COLOR_BG = {42, 30, 25, 255};
static const Color COLOR_GOLD = {248, 204, 102, 255};
static const Color COLOR_LEGAL = {96, 210, 132, 210};
static const Color COLOR_LEGAL_HOVER = {130, 240, 162, 245};

static constexpr float BOARD_NODE_RATIO = 368.0f / 1024.0f;
static constexpr float PIECE_SIZE = 78.0f;

Game::Game(int width, int height)
    : screenWidth(width),
      screenHeight(height),
      board({(float)width * 0.5f, (float)height * 0.5f + 45.0f}, 220.0f),
      currentPlayer(0),
      selectedPoint(-1),
      hoveredPoint(-1),
      state(GameState::Menu),
      mode(GameMode::None),
      winner(-1),
      muted(false),
      animating(false),
      animPlayer(0),
      animFrom(0),
      animTo(0),
      animProgress(0.0f),
      aiTimer(0.0f) {
    for (int i = 0; i < 9; i++) {
        cells[i] = -1;
    }

    float menuColX = 710.0f;
    btnVsAI = {{menuColX - 185.0f, 310.0f, 370.0f, 86.0f}};
    btnLocal = {{menuColX - 185.0f, 420.0f, 370.0f, 86.0f}};

    btnMenu = {{20.0f, 15.0f, 152.0f, 54.0f}};
    btnRestart = {{(float)screenWidth - 244.0f, 15.0f, 152.0f, 54.0f}};
    btnSound = {{(float)screenWidth - 74.0f, 15.0f, 54.0f, 54.0f}};
    float plaqueTop = (float)screenHeight * 0.5f - 134.0f + 22.0f;
    btnPlayAgain = {{(float)screenWidth * 0.5f - 132.0f, plaqueTop + 166.0f, 264.0f, 72.0f}};
}

Game::~Game() {
    assets.unload();
}

void Game::init() {
    assets.load();
    state = GameState::Menu;
}

void Game::playSfx(Sound sound) const {
    if (!muted && sound.frameCount > 0) {
        PlaySound(sound);
    }
}

void Game::startMatch(GameMode selectedMode) {
    mode = selectedMode;
    resetBoard();
}

void Game::resetBoard() {
    for (int i = 0; i < 9; i++) {
        cells[i] = -1;
    }
    cells[7] = 0;
    cells[0] = 0;
    cells[1] = 0;
    cells[3] = 1;
    cells[4] = 1;
    cells[5] = 1;

    currentPlayer = 0;
    selectedPoint = -1;
    hoveredPoint = -1;
    legalMoves.clear();
    state = GameState::Playing;
    winner = -1;
    animating = false;
    animProgress = 0.0f;
    aiTimer = 0.0f;

    positionCounts.clear();
    positionCounts[makePositionKey()] = 1;
}

bool Game::isHumanTurn() const {
    if (state != GameState::Playing || animating) {
        return false;
    }
    if (mode == GameMode::VsComputer) {
        return currentPlayer == 0;
    }
    return mode == GameMode::Local;
}

std::string Game::makePositionKey() const {
    std::string key;
    key.reserve(10);
    for (int i = 0; i < 9; i++) {
        key += (char)('0' + (cells[i] + 1));
    }
    key += (char)('0' + currentPlayer);
    return key;
}

bool Game::updateSoundButton(Vector2 mouse) {
    btnSound.update(mouse);
    if (btnSound.isClicked(mouse)) {
        muted = !muted;
        if (!muted) {
            playSfx(assets.sfxClick);
        }
        return true;
    }
    return false;
}

void Game::update() {
    Vector2 mouse = GetMousePosition();
    if (updateSoundButton(mouse)) {
        return;
    }

    if (state == GameState::Menu) {
        updateMenu(mouse);
        return;
    }

    btnMenu.update(mouse);
    btnRestart.update(mouse);

    if (btnMenu.isClicked(mouse)) {
        playSfx(assets.sfxClick);
        mode = GameMode::None;
        state = GameState::Menu;
        return;
    }

    if (state == GameState::Win || state == GameState::Draw) {
        btnPlayAgain.update(mouse);
    }

    if (animating) {
        updateAnimation();
        return;
    }

    if (btnRestart.isClicked(mouse)) {
        playSfx(assets.sfxClick);
        resetBoard();
        return;
    }

    if (state == GameState::Win || state == GameState::Draw) {
        if (btnPlayAgain.isClicked(mouse)) {
            playSfx(assets.sfxClick);
            resetBoard();
        }
        return;
    }

    hoveredPoint = isHumanTurn() ? board.findPointAt(mouse) : -1;

    if (mode == GameMode::VsComputer && currentPlayer == 1) {
        aiTimer += GetFrameTime();
        if (aiTimer >= 0.45f) {
            aiTimer = 0.0f;
            auto move = AI::findBestMove(board, cells, 1, positionCounts);
            if (move.first != -1) {
                makeMove(move.first, move.second);
            }
        }
        return;
    }

    if (isHumanTurn()) {
        handleBoardClick(mouse);
    }
}

void Game::updateMenu(Vector2 mouse) {
    btnVsAI.update(mouse);
    btnLocal.update(mouse);

    if (btnVsAI.isClicked(mouse)) {
        playSfx(assets.sfxClick);
        startMatch(GameMode::VsComputer);
    } else if (btnLocal.isClicked(mouse)) {
        playSfx(assets.sfxClick);
        startMatch(GameMode::Local);
    }
}

void Game::updateAnimation() {
    animProgress += GetFrameTime() / 0.22f;
    if (animProgress < 1.0f) {
        return;
    }

    animProgress = 1.0f;
    animating = false;
    selectedPoint = -1;
    legalMoves.clear();

    if (board.checkWin(cells, animPlayer)) {
        winner = animPlayer;
        state = GameState::Win;
        playSfx(assets.sfxWin);
        return;
    }

    currentPlayer = 1 - currentPlayer;
    std::string key = makePositionKey();
    positionCounts[key]++;

    if (positionCounts[key] >= 3) {
        state = GameState::Draw;
        playSfx(assets.sfxDraw);
    } else if (!board.hasLegalMove(cells, currentPlayer)) {
        winner = 1 - currentPlayer;
        state = GameState::Win;
        playSfx(assets.sfxWin);
    }
}

void Game::handleBoardClick(Vector2 mouse) {
    if (!IsMouseButtonPressed(MOUSE_LEFT_BUTTON)) {
        return;
    }

    int clicked = board.findPointAt(mouse);
    if (clicked == -1) {
        selectedPoint = -1;
        legalMoves.clear();
        return;
    }

    if (selectedPoint != -1) {
        auto it = std::find(legalMoves.begin(), legalMoves.end(), clicked);
        if (it != legalMoves.end()) {
            makeMove(selectedPoint, clicked);
            return;
        }
    }

    if (cells[clicked] == currentPlayer) {
        if (selectedPoint == clicked) {
            selectedPoint = -1;
            legalMoves.clear();
        } else {
            selectPiece(clicked);
            playSfx(assets.sfxSelect);
        }
    } else {
        selectedPoint = -1;
        legalMoves.clear();
    }
}

void Game::selectPiece(int index) {
    selectedPoint = index;
    legalMoves.clear();
    for (int next : board.neighbors(index)) {
        if (cells[next] == -1) {
            legalMoves.push_back(next);
        }
    }
}

void Game::makeMove(int from, int to) {
    if (state != GameState::Playing || animating) return;
    if (from < 0 || from > 8 || to < 0 || to > 8) return;
    if (cells[from] != currentPlayer || cells[to] != -1) return;

    auto adj = board.neighbors(from);
    if (std::find(adj.begin(), adj.end(), to) == adj.end()) return;

    cells[to] = cells[from];
    cells[from] = -1;
    selectedPoint = -1;
    legalMoves.clear();

    animating = true;
    animPlayer = currentPlayer;
    animFrom = from;
    animTo = to;
    animProgress = 0.0f;
    playSfx(assets.sfxMove);
}

void Game::draw() {
    BeginDrawing();
    ClearBackground(COLOR_BG);

    if (state == GameState::Menu) {
        drawMenu();
        EndDrawing();
        return;
    }

    UI::drawTextureFitted(assets.backgroundGame, {0.0f, 0.0f, (float)screenWidth, (float)screenHeight});
    drawBoard();
    drawHighlights();
    drawPieces();
    drawHUD();

    if (state == GameState::Win || state == GameState::Draw) {
        drawVictoryOverlay();
    }

    EndDrawing();
}

void Game::drawMenu() const {
    Texture2D bg = (assets.backgroundMenu.id != 0) ? assets.backgroundMenu : assets.backgroundGame;
    UI::drawTextureFitted(bg, {0.0f, 0.0f, (float)screenWidth, (float)screenHeight});

    float menuColX = 710.0f;
    float logoW = 460.0f;
    float logoH = 110.0f;
    UI::drawTextureFitted(assets.titleLogo, {menuColX - logoW * 0.5f, 152.0f, logoW, logoH});

    btnVsAI.draw(assets.btnVsAI);
    btnLocal.draw(assets.btnLocal);
    btnSound.draw(muted ? assets.btnSoundOff : assets.btnSoundOn);
}

void Game::drawBoard() const {
    if (assets.board.id != 0) {
        float drawSize = board.radius / BOARD_NODE_RATIO;
        Rectangle dest = {
            board.center.x - drawSize * 0.5f,
            board.center.y - drawSize * 0.5f,
            drawSize,
            drawSize
        };
        UI::drawTextureFitted(assets.board, dest);
    } else {
        board.drawFallback();
    }
}

void Game::drawHighlights() const {
    float pulse = 0.5f + 0.5f * sinf((float)GetTime() * 5.0f);

    if (hoveredPoint != -1 && hoveredPoint != selectedPoint && cells[hoveredPoint] == currentPlayer && isHumanTurn()) {
        Vector2 p = board.point(hoveredPoint);
        DrawRing(p, 32.0f, 36.5f, 0.0f, 360.0f, 36, {255, 235, 180, 150});
    }

    if (selectedPoint != -1 && !animating) {
        Vector2 p = board.point(selectedPoint);
        float inner = 33.0f + pulse * 2.5f;
        DrawRing(p, inner, inner + 5.5f, 0.0f, 360.0f, 40, COLOR_GOLD);
    }

    for (int move : legalMoves) {
        Vector2 p = board.point(move);
        bool hovered = (move == hoveredPoint);
        Color col = hovered ? COLOR_LEGAL_HOVER : COLOR_LEGAL;
        float radius = hovered ? 21.0f : 17.0f;
        DrawCircleV(p, radius, {col.r, col.g, col.b, (unsigned char)(hovered ? 115 : 80)});
        DrawRing(p, radius, radius + 4.5f, 0.0f, 360.0f, 32, col);
        DrawCircleV(p, 6.0f, col);
    }
}

void Game::drawPieceAt(Vector2 pos, int player, float size) const {
    Texture2D tex = (player == 0) ? assets.pieceBlack : assets.pieceCream;
    UI::drawTextureFitted(tex, {pos.x - size * 0.5f, pos.y - size * 0.5f, size, size});
}

void Game::drawPieces() const {
    for (int i = 0; i < 9; i++) {
        if (cells[i] == -1) continue;
        if (animating && i == animTo) continue;
        float size = (i == selectedPoint) ? (PIECE_SIZE + 5.0f) : PIECE_SIZE;
        drawPieceAt(board.point(i), cells[i], size);
    }

    if (animating) {
        Vector2 start = board.point(animFrom);
        Vector2 end = board.point(animTo);
        float t = animProgress;
        float smooth = t * t * (3.0f - 2.0f * t);
        Vector2 pos = {
            start.x + (end.x - start.x) * smooth,
            start.y + (end.y - start.y) * smooth
        };
        drawPieceAt(pos, animPlayer, PIECE_SIZE + 5.0f);
    }
}

void Game::drawPlayerCard(Texture2D texture, Rectangle rect, bool active) const {
    Rectangle dest = rect;
    Color tint = {160, 154, 146, 230};
    if (active) {
        dest.x -= 4.0f;
        dest.y -= 2.0f;
        dest.width += 8.0f;
        dest.height += 4.0f;
        tint = WHITE;
    }
    UI::drawTextureFitted(texture, dest, tint);
}

void Game::drawHUD() const {
    UI::drawTextureFitted(assets.hudBar, {0.0f, 0.0f, (float)screenWidth, 90.0f});

    btnMenu.draw(assets.btnMenu);
    btnRestart.draw(assets.btnRestart);
    btnSound.draw(muted ? assets.btnSoundOff : assets.btnSoundOn);

    if (state == GameState::Playing) {
        Texture2D turnTex = {};
        if (mode == GameMode::VsComputer) {
            turnTex = (currentPlayer == 0) ? assets.turnYour : assets.turnAI;
        } else {
            turnTex = (currentPlayer == 0) ? assets.turnP1 : assets.turnP2;
        }
        float bannerW = 340.0f;
        float bannerH = 64.0f;
        UI::drawTextureFitted(turnTex, {(float)screenWidth * 0.5f - bannerW * 0.5f, 10.0f, bannerW, bannerH});
    }

    Texture2D leftCard = (mode == GameMode::VsComputer) ? assets.cardYou : assets.cardP1;
    Texture2D rightCard = (mode == GameMode::VsComputer) ? assets.cardAI : assets.cardP2;
    bool leftActive = (state == GameState::Playing && currentPlayer == 0);
    bool rightActive = (state == GameState::Playing && currentPlayer == 1);

    drawPlayerCard(leftCard, {20.0f, 114.0f, 184.0f, 84.0f}, leftActive);
    drawPlayerCard(rightCard, {(float)screenWidth - 204.0f, 114.0f, 184.0f, 84.0f}, rightActive);
}

void Game::drawVictoryOverlay() {
    if (state == GameState::Win && winner >= 0) {
        static const int lines[4][2] = { {0, 4}, {1, 5}, {2, 6}, {3, 7} };
        for (int i = 0; i < 4; i++) {
            int a = lines[i][0];
            int b = lines[i][1];
            if (cells[a] == winner && cells[8] == winner && cells[b] == winner) {
                Vector2 pa = board.point(a);
                Vector2 pb = board.point(b);
                DrawLineEx(pa, pb, 10.0f, {248, 204, 102, 160});
                DrawLineEx(pa, pb, 4.0f, {255, 245, 200, 240});
            }
        }
    }

    DrawRectangle(0, 86, screenWidth, screenHeight - 86, {0, 0, 0, 125});

    Texture2D plaque = assets.winDraw;
    if (state == GameState::Win) {
        if (mode == GameMode::VsComputer) {
            plaque = (winner == 0) ? assets.winYou : assets.winAI;
        } else {
            plaque = (winner == 0) ? assets.winP1 : assets.winP2;
        }
    }

    float cx = (float)screenWidth * 0.5f;
    float plaqueW = 520.0f;
    float plaqueH = 268.0f;
    Rectangle plaqueRect = {cx - plaqueW * 0.5f, (float)screenHeight * 0.5f - plaqueH * 0.5f + 22.0f, plaqueW, plaqueH};
    UI::drawTextureFitted(plaque, plaqueRect);

    btnPlayAgain.rect = {cx - 132.0f, plaqueRect.y + plaqueH - 102.0f, 264.0f, 72.0f};
    btnPlayAgain.draw(assets.btnPlayAgain);
}
