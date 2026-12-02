# Shisima

A desktop and browser implementation of **Shisima**, the traditional Kenyan three-in-a-row strategy game, featuring pre-rendered 3D carved wood, sandstone, basalt, ivory, and antique bronze assets created in Blender.

**[Play in Browser (GitHub Pages)](https://gr33nops.github.io/shisima/)**

<p align="center">
  <img src="media/gameplay.gif" alt="Shisima gameplay" width="680">
</p>

## Rules

- Each player starts with three stones on opposite sides of the octagonal board.
- On your turn, slide one stone along a line to an adjacent empty point (no jumping).
- The first player to align all three stones in a straight line through the center water hole wins.
- Repeating the exact same board position three times results in a draw.

## Modes

- **Play vs AI** — Play as Basalt against a minimax AI opponent.
- **Local 2 Players** — Pass-and-play on the same device.

## Project Structure

```
Shisima/
├── index.html          # Browser entry point (GitHub Pages)
├── web/
│   └── game.js         # HTML5 Canvas implementation
├── src/
│   ├── main.cpp        # Native window & audio setup (raylib)
│   ├── game.h / .cpp   # Game loop, turns, animation, screens
│   ├── board.h / .cpp  # Board geometry, neighbors, win checks
│   ├── ai.h / .cpp     # Minimax AI with alpha-beta pruning
│   ├── assets.h / .cpp # Texture & sound loading
│   └── ui.h / .cpp     # Button & image drawing helpers
├── assets/             # 3D Blender-rendered sprites, icon, and WAV sound effects
├── media/              # Gameplay GIF
├── tools/              # Blender & audio generation scripts
└── CMakeLists.txt      # Native C++17 / raylib build config
```

## Build Desktop Version (C++ / raylib)

Requires CMake 3.16+, a C++17 compiler, and [raylib](https://www.raylib.com/).

```bash
cmake -B build
cmake --build build
```

Run `build/shisima.exe` (Windows) or `./build/shisima` (Linux/macOS) from the project root so the `assets/` folder is found.
