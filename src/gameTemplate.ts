export type GameFile = { name: string; path: string; language: string; content: string };

function escapeHtml(value: string): string {
  return value.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

/** Deterministic offline starter game. This is a tested template, not model-generated code. */
export function generateCoinCollectorGame(title = "Coin Quest"): GameFile[] {
  const safeTitle = escapeHtml(title || "Coin Quest");
  const html = `<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
  <meta name="theme-color" content="#101827">
  <title>${safeTitle}</title>
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <main class="game-shell">
    <header class="topbar"><div><p class="eyebrow">OFFLINE ARCADE</p><h1>${safeTitle}</h1></div><div class="score-card">SCORE <strong id="score">0</strong></div></header>
    <p class="help">Move with ← → or A / D. Collect the gold coin!</p>
    <div class="game-frame"><canvas id="game" width="720" height="420" aria-label="2D coin collection game"></canvas><div id="message" class="message" role="status">Press Start to play</div></div>
    <div class="actions"><button id="start" class="start">Start game</button><button id="reset" class="reset">Restart</button></div>
    <div class="touch-controls" aria-label="Touch controls"><button id="left" aria-label="Move left">◀</button><button id="right" aria-label="Move right">▶</button></div>
    <p class="footer">A small 2D game built with HTML, CSS and JavaScript.</p>
  </main>
  <script src="app.js"></script>
</body>
</html>`;
  const css = `:root{color-scheme:dark;font-family:Inter,system-ui,sans-serif;background:#101827;color:#f8fafc}*{box-sizing:border-box}body{margin:0;min-height:100vh;background:radial-gradient(ellipse at 50% 0%,#263c60,#101827 62%);padding:24px}.game-shell{width:min(100%,820px);margin:0 auto}.topbar{display:flex;align-items:center;justify-content:space-between;gap:16px}.eyebrow{font-size:11px;letter-spacing:3px;color:#f6c453;font-weight:800;margin:0 0 5px}.topbar h1{font-size:clamp(25px,6vw,38px);margin:0}.score-card{background:#1e293b;border:1px solid #ffffff20;border-radius:14px;padding:10px 16px;color:#f6c453;font-size:11px;letter-spacing:1px}.score-card strong{display:block;color:white;font-size:25px;text-align:center}.help{color:#cbd5e1;text-align:center;margin:20px 0 12px}.game-frame{position:relative;border:1px solid #f6c45370;border-radius:20px;overflow:hidden;background:#17243a;box-shadow:0 20px 60px #0006}canvas{display:block;width:100%;height:auto;touch-action:none}.message{position:absolute;inset:0;display:grid;place-items:center;background:#0b1220a8;color:#fff;font-weight:800;font-size:clamp(18px,4vw,28px);text-align:center;pointer-events:none}.message.hidden{display:none}.actions,.touch-controls{display:flex;justify-content:center;gap:12px;margin-top:16px}.actions button,.touch-controls button{border:0;border-radius:12px;padding:12px 22px;font-weight:800;font-size:15px;cursor:pointer}.start{background:#f6c453;color:#172033}.reset,.touch-controls button{background:#26364f;color:white;border:1px solid #ffffff25!important}.touch-controls button{min-width:100px;font-size:22px;touch-action:none}.footer{text-align:center;color:#94a3b8;font-size:12px;margin-top:22px}@media(max-width:520px){body{padding:16px}.topbar{align-items:flex-start}.help{font-size:13px}.touch-controls button{flex:1}}`;
  const js = `(() => {
  const canvas = document.getElementById("game");
  const ctx = canvas.getContext("2d");
  const scoreNode = document.getElementById("score");
  const message = document.getElementById("message");
  const startButton = document.getElementById("start");
  const resetButton = document.getElementById("reset");
  const keys = new Set();
  const player = { x: 70, y: 330, w: 34, h: 42, speed: 5 };
  const coin = { x: 500, y: 210, r: 13 };
  let score = 0;
  let running = false;
  let frame = 0;
  function placeCoin() { coin.x = 45 + Math.random() * 630; coin.y = 75 + Math.random() * 285; }
  function draw() {
    ctx.clearRect(0, 0, 720, 420);
    const sky = ctx.createLinearGradient(0, 0, 0, 420);
    sky.addColorStop(0, "#243b5c"); sky.addColorStop(1, "#142238");
    ctx.fillStyle = sky; ctx.fillRect(0, 0, 720, 420);
    ctx.fillStyle = "#1b684d"; ctx.fillRect(0, 365, 720, 55);
    ctx.strokeStyle = "#ffffff14"; ctx.lineWidth = 1;
    for (let x = 0; x <= 720; x += 40) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, 365); ctx.stroke(); }
    ctx.fillStyle = "#f6c453"; ctx.beginPath(); ctx.arc(coin.x, coin.y, coin.r + Math.sin(frame / 8) * 2, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "#fff1b8"; ctx.beginPath(); ctx.arc(coin.x - 4, coin.y - 4, 4, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "#52c7ff"; ctx.fillRect(player.x, player.y, player.w, player.h);
    ctx.fillStyle = "#e9f8ff"; ctx.fillRect(player.x + 7, player.y + 9, 6, 6); ctx.fillRect(player.x + 21, player.y + 9, 6, 6);
    ctx.fillStyle = "#102033"; ctx.fillRect(player.x + 11, player.y + 26, 13, 4);
  }
  function tick() {
    if (!running) return;
    frame++;
    if (keys.has("ArrowLeft") || keys.has("a")) player.x -= player.speed;
    if (keys.has("ArrowRight") || keys.has("d")) player.x += player.speed;
    player.x = Math.max(0, Math.min(720 - player.w, player.x));
    const dx = player.x + player.w / 2 - coin.x;
    const dy = player.y + player.h / 2 - coin.y;
    if (Math.hypot(dx, dy) < 31) { score++; scoreNode.textContent = String(score); placeCoin(); }
    draw();
    requestAnimationFrame(tick);
  }
  function start() { if (running) return; running = true; message.classList.add("hidden"); startButton.textContent = "Playing…"; tick(); }
  function restart() { running = false; score = 0; frame = 0; player.x = 70; scoreNode.textContent = "0"; placeCoin(); message.textContent = "Press Start to play"; message.classList.remove("hidden"); startButton.textContent = "Start game"; draw(); }
  window.addEventListener("keydown", event => { if (["ArrowLeft", "ArrowRight", " "].includes(event.key)) event.preventDefault(); keys.add(event.key.toLowerCase()); if (event.key === " " && !running) start(); });
  window.addEventListener("keyup", event => keys.delete(event.key.toLowerCase()));
  function hold(button, key) { const node = document.getElementById(button); node.addEventListener("pointerdown", event => { event.preventDefault(); keys.add(key); }); ["pointerup", "pointercancel", "pointerleave"].forEach(type => node.addEventListener(type, () => keys.delete(key))); }
  hold("left", "arrowleft"); hold("right", "arrowright");
  startButton.addEventListener("click", start); resetButton.addEventListener("click", restart);
  placeCoin(); draw();
})();`;
  return [
    { name: "index.html", path: "index.html", language: "html", content: html },
    { name: "style.css", path: "style.css", language: "css", content: css },
    { name: "app.js", path: "app.js", language: "javascript", content: js },
  ];
}
