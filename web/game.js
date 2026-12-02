const W = 1000;
const H = 750;
const BOARD_CX = W * 0.5;
const BOARD_CY = H * 0.5 + 45;
const BOARD_R = 220;
const BOARD_NODE_RATIO = 368 / 1024;
const PIECE_SIZE = 78;
const POINT_HIT_R = 40;
const WIN_LINES = [[0, 4], [1, 5], [2, 6], [3, 7]];

const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d");

const imgNames = [
  "board", "piece_black", "piece_cream", "bg_table", "bg_menu", "hud_bar",
  "title_logo", "btn_vs_ai", "btn_local", "btn_menu", "btn_restart",
  "btn_play_again", "btn_sound_on", "btn_sound_off", "card_you", "card_ai",
  "card_p1", "card_p2", "turn_your", "turn_ai", "turn_p1", "turn_p2",
  "win_you", "win_ai", "win_p1", "win_p2", "win_draw"
];

const images = {};
for (const name of imgNames) {
  const img = new Image();
  img.src = `assets/${name}.png`;
  images[name] = img;
}

const sfxNames = ["click", "select", "move", "win", "draw"];
const sfx = {};
for (const name of sfxNames) {
  const audio = new Audio(`assets/sfx/${name}.wav`);
  audio.preload = "auto";
  sfx[name] = audio;
}

function playSfx(name) {
  if (muted || !sfx[name]) return;
  const a = sfx[name].cloneNode();
  a.volume = 0.85;
  a.play().catch(() => {});
}

function pointPos(index) {
  if (index === 8) return { x: BOARD_CX, y: BOARD_CY };
  const angle = index * ((2 * Math.PI) / 8) - Math.PI / 2;
  return {
    x: BOARD_CX + Math.cos(angle) * BOARD_R,
    y: BOARD_CY + Math.sin(angle) * BOARD_R
  };
}

function neighbors(index) {
  if (index === 8) return [0, 1, 2, 3, 4, 5, 6, 7];
  return [8, (index + 7) % 8, (index + 1) % 8];
}

function findPointAt(mx, my) {
  for (let i = 0; i < 9; i++) {
    const p = pointPos(i);
    const dx = mx - p.x;
    const dy = my - p.y;
    if (dx * dx + dy * dy <= POINT_HIT_R * POINT_HIT_R) return i;
  }
  return -1;
}

function checkWin(c, player) {
  if (c[8] !== player) return false;
  for (const [a, b] of WIN_LINES) {
    if (c[a] === player && c[b] === player) return true;
  }
  return false;
}

function hasLegalMove(c, player) {
  for (let i = 0; i < 9; i++) {
    if (c[i] !== player) continue;
    for (const n of neighbors(i)) {
      if (c[n] === -1) return true;
    }
  }
  return false;
}

function makeKey(c, player) {
  let s = "";
  for (let i = 0; i < 9; i++) s += String(c[i] + 1);
  return s + String(player);
}

function evaluateBoard(c) {
  let score = 0;
  if (c[8] === 1) score += 60;
  else if (c[8] === 0) score -= 60;
  for (const [a, b] of WIN_LINES) {
    const ai = (c[a] === 1) + (c[8] === 1) + (c[b] === 1);
    const hu = (c[a] === 0) + (c[8] === 0) + (c[b] === 0);
    if (ai === 2 && hu === 0) score += 25;
    if (hu === 2 && ai === 0) score -= 25;
  }
  return score;
}

function minimax(c, depth, player, alpha, beta) {
  if (checkWin(c, 1)) return 10000 + depth;
  if (checkWin(c, 0)) return -10000 - depth;
  if (depth === 0) return evaluateBoard(c);

  const maximize = player === 1;
  let best = maximize ? -1000000 : 1000000;
  let moved = false;

  for (let from = 0; from < 9; from++) {
    if (c[from] !== player) continue;
    for (const to of neighbors(from)) {
      if (c[to] !== -1) continue;
      moved = true;
      c[from] = -1;
      c[to] = player;
      const val = minimax(c, depth - 1, 1 - player, alpha, beta);
      c[to] = -1;
      c[from] = player;
      if (maximize) {
        if (val > best) best = val;
        if (best > alpha) alpha = best;
      } else {
        if (val < best) best = val;
        if (best < beta) beta = best;
      }
      if (beta <= alpha) return best;
    }
  }
  if (!moved) return maximize ? -10000 - depth : 10000 + depth;
  return best;
}

function findBestMove(c, aiPlayer, counts) {
  let bestScore = aiPlayer === 1 ? -1000000 : 1000000;
  let bestMove = null;
  for (let from = 0; from < 9; from++) {
    if (c[from] !== aiPlayer) continue;
    for (const to of neighbors(from)) {
      if (c[to] !== -1) continue;
      c[from] = -1;
      c[to] = aiPlayer;
      let score;
      if (checkWin(c, aiPlayer)) {
        score = aiPlayer === 1 ? 100000 : -100000;
      } else {
        score = minimax(c, 5, 1 - aiPlayer, -1000000, 1000000);
        const key = makeKey(c, 1 - aiPlayer);
        if ((counts.get(key) || 0) >= 2) score = 0;
      }
      c[to] = -1;
      c[from] = aiPlayer;
      const better = aiPlayer === 1 ? score > bestScore : score < bestScore;
      if (better) {
        bestScore = score;
        bestMove = [from, to];
      }
    }
  }
  return bestMove;
}

let state = "menu";
let mode = "none";
let cells = Array(9).fill(-1);
let currentPlayer = 0;
let selectedPoint = -1;
let hoveredPoint = -1;
let legalMoves = [];
let winner = -1;
let muted = false;

let animating = false;
let animPlayer = 0;
let animFrom = 0;
let animTo = 0;
let animProgress = 0;
let aiTimer = 0;
let posCounts = new Map();

const mouse = { x: -1, y: -1 };

const menuColX = 710;
const plaqueTop = H * 0.5 - 134 + 22;
const buttons = {
  vsAI: { x: menuColX - 185, y: 310, w: 370, h: 86 },
  local: { x: menuColX - 185, y: 420, w: 370, h: 86 },
  menu: { x: 20, y: 15, w: 152, h: 54 },
  restart: { x: W - 244, y: 15, w: 152, h: 54 },
  sound: { x: W - 74, y: 15, w: 54, h: 54 },
  playAgain: { x: W * 0.5 - 132, y: plaqueTop + 166, w: 264, h: 72 }
};

function hitRect(r, mx, my) {
  return mx >= r.x && mx <= r.x + r.w && my >= r.y && my <= r.y + r.h;
}

function resetBoard() {
  cells = Array(9).fill(-1);
  cells[7] = 0; cells[0] = 0; cells[1] = 0;
  cells[3] = 1; cells[4] = 1; cells[5] = 1;
  currentPlayer = 0;
  selectedPoint = -1;
  hoveredPoint = -1;
  legalMoves = [];
  state = "playing";
  winner = -1;
  animating = false;
  animProgress = 0;
  aiTimer = 0;
  posCounts = new Map();
  posCounts.set(makeKey(cells, currentPlayer), 1);
}

function isHumanTurn() {
  if (state !== "playing" || animating) return false;
  if (mode === "ai") return currentPlayer === 0;
  return mode === "local";
}

function makeMove(from, to) {
  if (state !== "playing" || animating) return;
  if (cells[from] !== currentPlayer || cells[to] !== -1) return;
  if (!neighbors(from).includes(to)) return;

  cells[to] = cells[from];
  cells[from] = -1;
  selectedPoint = -1;
  legalMoves = [];

  animating = true;
  animPlayer = currentPlayer;
  animFrom = from;
  animTo = to;
  animProgress = 0;
  playSfx("move");
}

function getCanvasCoords(e) {
  const rect = canvas.getBoundingClientRect();
  return {
    x: ((e.clientX - rect.left) / rect.width) * W,
    y: ((e.clientY - rect.top) / rect.height) * H
  };
}

canvas.addEventListener("pointermove", (e) => {
  const p = getCanvasCoords(e);
  mouse.x = p.x;
  mouse.y = p.y;
});

canvas.addEventListener("pointerdown", (e) => {
  const p = getCanvasCoords(e);
  mouse.x = p.x;
  mouse.y = p.y;

  if (hitRect(buttons.sound, p.x, p.y)) {
    muted = !muted;
    if (!muted) playSfx("click");
    return;
  }

  if (state === "menu") {
    if (hitRect(buttons.vsAI, p.x, p.y)) {
      playSfx("click");
      mode = "ai";
      resetBoard();
    } else if (hitRect(buttons.local, p.x, p.y)) {
      playSfx("click");
      mode = "local";
      resetBoard();
    }
    return;
  }

  if (hitRect(buttons.menu, p.x, p.y)) {
    playSfx("click");
    mode = "none";
    state = "menu";
    return;
  }

  if (animating) return;

  if (hitRect(buttons.restart, p.x, p.y)) {
    playSfx("click");
    resetBoard();
    return;
  }

  if (state === "win" || state === "draw") {
    if (hitRect(buttons.playAgain, p.x, p.y)) {
      playSfx("click");
      resetBoard();
    }
    return;
  }

  if (!isHumanTurn()) return;

  const clicked = findPointAt(p.x, p.y);
  if (clicked === -1) {
    selectedPoint = -1;
    legalMoves = [];
    return;
  }

  if (selectedPoint !== -1 && legalMoves.includes(clicked)) {
    makeMove(selectedPoint, clicked);
    return;
  }

  if (cells[clicked] === currentPlayer) {
    if (selectedPoint === clicked) {
      selectedPoint = -1;
      legalMoves = [];
    } else {
      selectedPoint = clicked;
      legalMoves = neighbors(clicked).filter((n) => cells[n] === -1);
      playSfx("select");
    }
  } else {
    selectedPoint = -1;
    legalMoves = [];
  }
});

function drawImg(name, x, y, w, h, alpha = 1) {
  const img = images[name];
  if (!img || !img.complete || img.naturalWidth === 0) return;
  if (alpha < 1) ctx.globalAlpha = alpha;
  ctx.drawImage(img, x, y, w, h);
  if (alpha < 1) ctx.globalAlpha = 1;
}

function drawButton(name, r) {
  const hov = hitRect(r, mouse.x, mouse.y);
  if (hov) {
    ctx.save();
    ctx.filter = "brightness(1.12)";
    drawImg(name, r.x - 3, r.y - 2, r.w + 6, r.h + 4);
    ctx.restore();
  } else {
    drawImg(name, r.x, r.y, r.w, r.h);
  }
}

function drawCard(name, x, y, w, h, active) {
  if (active) {
    drawImg(name, x - 4, y - 2, w + 8, h + 4, 1);
  } else {
    ctx.save();
    ctx.filter = "brightness(0.68)";
    drawImg(name, x, y, w, h, 0.92);
    ctx.restore();
  }
}

function update(dt) {
  if (state !== "playing") return;

  if (animating) {
    animProgress += dt / 0.22;
    if (animProgress >= 1) {
      animProgress = 1;
      animating = false;
      selectedPoint = -1;
      legalMoves = [];

      if (checkWin(cells, animPlayer)) {
        winner = animPlayer;
        state = "win";
        playSfx("win");
        return;
      }

      currentPlayer = 1 - currentPlayer;
      const key = makeKey(cells, currentPlayer);
      const count = (posCounts.get(key) || 0) + 1;
      posCounts.set(key, count);

      if (count >= 3) {
        state = "draw";
        playSfx("draw");
      } else if (!hasLegalMove(cells, currentPlayer)) {
        winner = 1 - currentPlayer;
        state = "win";
        playSfx("win");
      }
    }
    return;
  }

  hoveredPoint = isHumanTurn() ? findPointAt(mouse.x, mouse.y) : -1;

  if (mode === "ai" && currentPlayer === 1) {
    aiTimer += dt;
    if (aiTimer >= 0.45) {
      aiTimer = 0;
      const mv = findBestMove(cells, 1, posCounts);
      if (mv) makeMove(mv[0], mv[1]);
    }
  }
}

function draw(nowSec) {
  ctx.fillStyle = "#2a1e19";
  ctx.fillRect(0, 0, W, H);

  if (state === "menu") {
    drawImg("bg_menu", 0, 0, W, H);
    drawImg("title_logo", menuColX - 230, 152, 460, 110);
    drawButton("btn_vs_ai", buttons.vsAI);
    drawButton("btn_local", buttons.local);
    drawButton(muted ? "btn_sound_off" : "btn_sound_on", buttons.sound);
    return;
  }

  drawImg("bg_table", 0, 0, W, H);

  const boardDrawSize = BOARD_R / BOARD_NODE_RATIO;
  drawImg("board", BOARD_CX - boardDrawSize * 0.5, BOARD_CY - boardDrawSize * 0.5, boardDrawSize, boardDrawSize);

  const pulse = 0.5 + 0.5 * Math.sin(nowSec * 5);

  if (hoveredPoint !== -1 && hoveredPoint !== selectedPoint && cells[hoveredPoint] === currentPlayer && isHumanTurn()) {
    const p = pointPos(hoveredPoint);
    ctx.beginPath();
    ctx.arc(p.x, p.y, 34, 0, Math.PI * 2);
    ctx.strokeStyle = "rgba(255, 235, 180, 0.62)";
    ctx.lineWidth = 4.5;
    ctx.stroke();
  }

  if (selectedPoint !== -1 && !animating) {
    const p = pointPos(selectedPoint);
    ctx.beginPath();
    ctx.arc(p.x, p.y, 35.5 + pulse * 2.5, 0, Math.PI * 2);
    ctx.strokeStyle = "rgba(248, 204, 102, 0.96)";
    ctx.lineWidth = 5.5;
    ctx.stroke();
  }

  for (const m of legalMoves) {
    const p = pointPos(m);
    const hov = m === hoveredPoint;
    const rad = hov ? 21 : 17;
    ctx.beginPath();
    ctx.arc(p.x, p.y, rad, 0, Math.PI * 2);
    ctx.fillStyle = hov ? "rgba(130, 240, 162, 0.45)" : "rgba(96, 210, 132, 0.32)";
    ctx.fill();
    ctx.strokeStyle = hov ? "rgba(130, 240, 162, 0.96)" : "rgba(96, 210, 132, 0.85)";
    ctx.lineWidth = 4;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(p.x, p.y, 6, 0, Math.PI * 2);
    ctx.fillStyle = hov ? "rgba(130, 240, 162, 0.96)" : "rgba(96, 210, 132, 0.85)";
    ctx.fill();
  }

  for (let i = 0; i < 9; i++) {
    if (cells[i] === -1) continue;
    if (animating && i === animTo) continue;
    const p = pointPos(i);
    const sz = i === selectedPoint ? PIECE_SIZE + 5 : PIECE_SIZE;
    drawImg(cells[i] === 0 ? "piece_black" : "piece_cream", p.x - sz * 0.5, p.y - sz * 0.5, sz, sz);
  }

  if (animating) {
    const a = pointPos(animFrom);
    const b = pointPos(animTo);
    const t = animProgress;
    const smooth = t * t * (3 - 2 * t);
    const px = a.x + (b.x - a.x) * smooth;
    const py = a.y + (b.y - a.y) * smooth;
    const sz = PIECE_SIZE + 5;
    drawImg(animPlayer === 0 ? "piece_black" : "piece_cream", px - sz * 0.5, py - sz * 0.5, sz, sz);
  }

  drawImg("hud_bar", 0, 0, W, 90);
  drawButton("btn_menu", buttons.menu);
  drawButton("btn_restart", buttons.restart);
  drawButton(muted ? "btn_sound_off" : "btn_sound_on", buttons.sound);

  if (state === "playing") {
    const turnName = mode === "ai"
      ? (currentPlayer === 0 ? "turn_your" : "turn_ai")
      : (currentPlayer === 0 ? "turn_p1" : "turn_p2");
    drawImg(turnName, W * 0.5 - 170, 10, 340, 64);
  }

  const leftCard = mode === "ai" ? "card_you" : "card_p1";
  const rightCard = mode === "ai" ? "card_ai" : "card_p2";
  drawCard(leftCard, 20, 114, 184, 84, state === "playing" && currentPlayer === 0);
  drawCard(rightCard, W - 204, 114, 184, 84, state === "playing" && currentPlayer === 1);

  if (state === "win" || state === "draw") {
    if (state === "win" && winner >= 0) {
      for (const [a, b] of WIN_LINES) {
        if (cells[a] === winner && cells[8] === winner && cells[b] === winner) {
          const pa = pointPos(a);
          const pb = pointPos(b);
          ctx.lineCap = "round";
          ctx.beginPath();
          ctx.moveTo(pa.x, pa.y);
          ctx.lineTo(pb.x, pb.y);
          ctx.strokeStyle = "rgba(248, 204, 102, 0.65)";
          ctx.lineWidth = 10;
          ctx.stroke();
          ctx.strokeStyle = "rgba(255, 245, 200, 0.95)";
          ctx.lineWidth = 4;
          ctx.stroke();
        }
      }
    }

    ctx.fillStyle = "rgba(0, 0, 0, 0.49)";
    ctx.fillRect(0, 86, W, H - 86);

    let plaque = "win_draw";
    if (state === "win") {
      plaque = mode === "ai"
        ? (winner === 0 ? "win_you" : "win_ai")
        : (winner === 0 ? "win_p1" : "win_p2");
    }
    drawImg(plaque, W * 0.5 - 260, plaqueTop, 520, 268);
    drawButton("btn_play_again", buttons.playAgain);
  }
}

let lastTime = performance.now();
function loop(now) {
  const dt = Math.min(0.05, (now - lastTime) / 1000);
  lastTime = now;
  update(dt);
  draw(now / 1000);
  requestAnimationFrame(loop);
}
requestAnimationFrame(loop);
