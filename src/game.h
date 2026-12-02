#pragma once

#include <raylib.h>
#include <map>
#include <string>
#include <vector>

#include "assets.h"
#include "board.h"
#include "ui.h"

enum class GameState { Menu, Playing, Win, Draw };
enum class GameMode { None, VsComputer, Local };

class Game {
public:
    Game(int width, int height);
    ~Game();

    void init();
    void update();
    void draw();

private:
    int screenWidth;
    int screenHeight;

    Board board;
    Assets assets;

    int cells[9];
    int currentPlayer;
    int selectedPoint;
    int hoveredPoint;
    std::vector<int> legalMoves;

    GameState state;
    GameMode mode;
    int winner;
    bool muted;

    bool animating;
    int animPlayer;
    int animFrom;
    int animTo;
    float animProgress;
    float aiTimer;

    std::map<std::string, int> positionCounts;

    Button btnVsAI;
    Button btnLocal;
    Button btnMenu;
    Button btnRestart;
    Button btnPlayAgain;
    Button btnSound;

    void startMatch(GameMode selectedMode);
    void resetBoard();
    void updateMenu(Vector2 mouse);
    bool updateSoundButton(Vector2 mouse);
    void updateAnimation();
    void handleBoardClick(Vector2 mouse);
    void selectPiece(int index);
    void makeMove(int from, int to);
    bool isHumanTurn() const;
    void playSfx(Sound sound) const;
    std::string makePositionKey() const;

    void drawMenu() const;
    void drawBoard() const;
    void drawHighlights() const;
    void drawPieces() const;
    void drawPieceAt(Vector2 pos, int player, float size) const;
    void drawHUD() const;
    void drawPlayerCard(Texture2D texture, Rectangle rect, bool active) const;
    void drawVictoryOverlay();
};
