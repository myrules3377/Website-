export type BrowserFile = { name: string; path: string; language: string; content: string };

function escapeHtml(value: string): string {
  return value.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function calculatorFiles(title: string, request: string): BrowserFile[] {
  const safeTitle = escapeHtml(title);
  const safeDescription = escapeHtml(request).slice(0, 400);
  const html = `<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#090b12">
  <title>${safeTitle}</title>
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <header class="topbar"><a class="brand" href="#"><span class="brand-mark">✦</span>${safeTitle}</a><button id="themeToggle" class="theme-toggle" type="button" aria-label="Switch color theme">☼ <span>Light mode</span></button></header>
  <main class="shell">
    <section class="intro"><p class="eyebrow">PRECISION • SIMPLICITY • STYLE</p><h1>Your VIP Calculator</h1><p class="subtext">${safeDescription}</p></section>
    <section class="calculator" aria-label="Calculator">
      <div class="display"><div id="history" class="history" aria-live="polite">Ready</div><output id="screen" class="screen" aria-live="polite" aria-label="Calculator display">0</output></div>
      <div class="keypad">
        <button class="key utility" data-action="clear" type="button">AC</button><button class="key utility" data-action="backspace" type="button" aria-label="Backspace">⌫</button><button class="key operator" data-value="%" type="button">%</button><button class="key operator" data-value="/" type="button">÷</button>
        <button class="key" data-value="7" type="button">7</button><button class="key" data-value="8" type="button">8</button><button class="key" data-value="9" type="button">9</button><button class="key operator" data-value="*" type="button">×</button>
        <button class="key" data-value="4" type="button">4</button><button class="key" data-value="5" type="button">5</button><button class="key" data-value="6" type="button">6</button><button class="key operator" data-value="-" type="button">−</button>
        <button class="key" data-value="1" type="button">1</button><button class="key" data-value="2" type="button">2</button><button class="key" data-value="3" type="button">3</button><button class="key operator" data-value="+" type="button">+</button>
        <button class="key utility" data-action="sign" type="button">±</button><button class="key" data-value="0" type="button">0</button><button class="key" data-value="." type="button">.</button><button class="key equals" data-action="equals" type="button">=</button>
      </div>
      <p class="hint">Keyboard supported · Esc to clear · Enter to calculate</p>
    </section>
    <p class="footer-note">Made for clear thinking. <span>◆</span> VIP Edition</p>
  </main>
  <script src="app.js"></script>
</body>
</html>`;
  const css = `:root{color-scheme:dark;--bg:#090b12;--panel:#111522;--key:#1a2030;--text:#f7f4ed;--muted:#929bad;--gold:#f4c96b;--line:#ffffff16;--shadow:0 24px 70px #0008}*{box-sizing:border-box}body{margin:0;min-height:100vh;background:radial-gradient(ellipse at 50% 0%,#332817 0,transparent 42%),var(--bg);color:var(--text);font-family:Inter,ui-sans-serif,system-ui,-apple-system,sans-serif;transition:background .25s,color .25s}.topbar{height:76px;padding:0 clamp(18px,6vw,80px);display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid var(--line)}.brand{color:var(--text);text-decoration:none;font-weight:800;letter-spacing:.3px}.brand-mark{color:var(--gold);margin-right:10px}.theme-toggle{border:1px solid var(--line);background:var(--panel);color:var(--text);border-radius:999px;padding:10px 15px;cursor:pointer}.shell{width:min(100% - 32px,510px);margin:54px auto 30px}.intro{text-align:center;margin-bottom:26px}.eyebrow{font-size:11px;letter-spacing:3px;color:var(--gold);font-weight:800}.intro h1{font-size:clamp(30px,7vw,42px);margin:12px 0 8px;letter-spacing:-1.5px}.subtext{color:var(--muted);font-size:14px;line-height:1.6;margin:0 auto;max-width:430px}.calculator{padding:20px;border:1px solid #f4c96b35;border-radius:26px;background:linear-gradient(145deg,#171d2b,#0e121c);box-shadow:var(--shadow),0 0 36px #f4c96b0b}.display{min-height:125px;padding:14px 12px 22px;display:flex;flex-direction:column;align-items:flex-end;justify-content:flex-end;overflow:hidden}.history{min-height:22px;color:var(--muted);font-size:14px;max-width:100%;overflow-wrap:anywhere}.screen{display:block;width:100%;text-align:right;font-size:clamp(36px,10vw,54px);font-weight:650;letter-spacing:-2px;overflow-wrap:anywhere}.keypad{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}.key{min-height:66px;border:1px solid var(--line);border-radius:17px;background:var(--key);color:var(--text);font-size:22px;font-weight:650;cursor:pointer;transition:transform .12s,border-color .12s,filter .12s;touch-action:manipulation}.key:active{transform:scale(.96);filter:brightness(1.25)}.key:focus-visible,.theme-toggle:focus-visible{outline:2px solid var(--gold);outline-offset:3px}.key.utility{color:var(--gold);background:#302817}.key.operator{color:var(--gold);background:#24202a}.key.equals{background:linear-gradient(145deg,#ffe49a,#d49a35);color:#211706;border:0;font-size:27px}.hint{text-align:center;color:var(--muted);font-size:11px;margin:17px 0 0}.footer-note{text-align:center;color:var(--muted);font-size:12px;margin-top:25px}.footer-note span{color:var(--gold);padding:0 5px}body.light{color-scheme:light;--bg:#f2f3f7;--panel:#fff;--key:#f0f1f5;--text:#171923;--muted:#666d7b;--line:#17192318;--shadow:0 20px 55px #27304a20;background:radial-gradient(ellipse at 50% 0%,#f8e8bf 0,transparent 45%),var(--bg)}body.light .calculator{background:linear-gradient(145deg,#fff,#f7f4ec);border-color:#d7b45e88}body.light .key.utility{background:#fff4d8}body.light .key.operator{background:#f6eddd}@media(max-width:420px){.shell{margin-top:35px}.calculator{padding:13px;border-radius:21px}.keypad{gap:8px}.key{min-height:60px;border-radius:14px}.topbar{height:64px}.theme-toggle{padding:9px 12px}.theme-toggle span{font-size:12px}}`;
  const js = `const screen = document.getElementById("screen");
const historyLine = document.getElementById("history");
const keypad = document.querySelector(".keypad");
const themeToggle = document.getElementById("themeToggle");
let expression = "";
let justEvaluated = false;

function render() { screen.textContent = expression || "0"; }
function showError(message) { historyLine.textContent = message; }
function calculate(source) {
  const tokens = source.match(/(?:\\d+\\.?\\d*|\\.\\d+)|[()+/%*-]|\\s+|\\+/g);
  if (!tokens || tokens.join("").replace(/\\s/g, "") !== source.replace(/\\s/g, "")) throw new Error("Invalid input");
  const clean = tokens.filter(t => !/^\\s+$/.test(t));
  let i = 0;
  function primary() {
    const token = clean[i++];
    if (token === "+" || token === "-") { const value = primary(); return token === "-" ? -value : value; }
    if (token === "(") { const value = sum(); if (clean[i++] !== ")") throw new Error("Missing )"); return value; }
    if (!token || !/^(?:\\d+\\.?\\d*|\\.\\d+)$/.test(token)) throw new Error("Check expression");
    return Number(token);
  }
  function product() {
    let value = primary();
    while (clean[i] === "*" || clean[i] === "/" || clean[i] === "%") {
      const op = clean[i++], right = primary();
      if ((op === "/" || op === "%") && right === 0) throw new Error("Cannot divide by zero");
      value = op === "*" ? value * right : op === "/" ? value / right : value % right;
    }
    return value;
  }
  function sum() {
    let value = product();
    while (clean[i] === "+" || clean[i] === "-") { const op = clean[i++], right = product(); value = op === "+" ? value + right : value - right; }
    return value;
  }
  const result = sum();
  if (i !== clean.length || !Number.isFinite(result)) throw new Error("Invalid calculation");
  return Number.parseFloat(result.toPrecision(12)).toString();
}
function append(value) {
  if (justEvaluated && /[0-9.]/.test(value)) expression = "";
  justEvaluated = false;
  if (/[+*/%]/.test(value) && !expression) { if (value !== "-") return; }
  if (value === "." && /(?:^|[+\\-*/%])\\d*\\.\\d*$/.test(expression)) return;
  expression += value; render(); showError(" ");
}
function runEquals() {
  if (!expression) return;
  try { const answer = calculate(expression); historyLine.textContent = expression + " ="; expression = answer; justEvaluated = true; render(); }
  catch (error) { showError(error instanceof Error ? error.message : "Invalid calculation"); }
}
function clearAll() { expression = ""; justEvaluated = false; historyLine.textContent = "Ready"; render(); }
keypad.addEventListener("click", event => {
  const button = event.target.closest("button"); if (!button) return;
  const action = button.dataset.action, value = button.dataset.value;
  if (action === "clear") clearAll();
  else if (action === "backspace") { expression = expression.slice(0, -1); justEvaluated = false; render(); }
  else if (action === "sign") { expression = expression.startsWith("-") ? expression.slice(1) : expression ? "-" + expression : "-"; render(); }
  else if (action === "equals") runEquals();
  else if (value) append(value);
});
document.addEventListener("keydown", event => {
  if (/^[0-9.+*/%()-]$/.test(event.key)) { event.preventDefault(); append(event.key); }
  else if (event.key === "Enter" || event.key === "=") { event.preventDefault(); runEquals(); }
  else if (event.key === "Backspace") { expression = expression.slice(0, -1); render(); }
  else if (event.key === "Escape") clearAll();
});
themeToggle.addEventListener("click", () => {
  document.body.classList.toggle("light");
  const light = document.body.classList.contains("light");
  themeToggle.innerHTML = light ? "☾ <span>Dark mode</span>" : "☼ <span>Light mode</span>";
  try { localStorage.setItem("vip-calculator-theme", light ? "light" : "dark"); } catch {}
});
try { if (localStorage.getItem("vip-calculator-theme") === "light") themeToggle.click(); } catch {}
render();`;
  const readme = `# ${title}

A responsive VIP calculator generated in the browser workspace.

## Features
- Addition, subtraction, multiplication, division and remainder
- Decimal values, sign toggle, clear and backspace
- Keyboard input (Enter to calculate, Escape to clear)
- Dark and light themes
- Responsive mobile and desktop layout

## Run
Open index.html in a modern browser. No build tools or internet connection are required.

## Original request
${request}
`;
  return [
    { name: "index.html", path: "index.html", language: "html", content: html },
    { name: "style.css", path: "style.css", language: "css", content: css },
    { name: "app.js", path: "app.js", language: "javascript", content: js },
    { name: "README.md", path: "README.md", language: "markdown", content: readme }
  ];
}


function todoFiles(title: string, request: string): BrowserFile[] {
  const safeTitle = escapeHtml(title);
  const html = '<!doctype html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + safeTitle + '</title><link rel="stylesheet" href="style.css"></head><body><header><b>✦ ' + safeTitle + '</b><button id="themeToggle" type="button">Light mode</button></header><main><p class="eyebrow">PLAN WITH PURPOSE</p><h1>Your tasks.<br><span>Your momentum.</span></h1><section class="panel"><form id="taskForm"><input id="taskInput" maxlength="180" placeholder="What needs to get done?" required><button class="add" type="submit">＋ Add task</button></form><div class="stats"><div><b id="totalCount">0</b><small>Total tasks</small></div><div><b id="completedCount">0</b><small>Completed</small></div><div><b id="activeCount">0</b><small>Remaining</small></div></div><div class="listhead"><h2>My tasks</h2><nav class="filters"><button type="button" data-filter="all">All</button><button type="button" data-filter="active">Active</button><button type="button" data-filter="completed">Completed</button></nav></div><ul id="taskList"></ul><p id="emptyState">No tasks yet. Add one above.</p></section></main><script src="app.js"></script></body></html>';
  const css = ':root{color-scheme:dark;--bg:#090b12;--panel:#151b28;--text:#f7f3e9;--muted:#9ba4b5;--gold:#f2c66d}*{box-sizing:border-box}body{margin:0;min-height:100vh;background:radial-gradient(ellipse at top,#49351c,transparent 45%),var(--bg);color:var(--text);font:16px system-ui}header{height:70px;padding:0 7%;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #ffffff20}header b,.eyebrow,h1 span{color:var(--gold)}button,input{font:inherit}button{cursor:pointer;border:1px solid #ffffff25;border-radius:10px;padding:10px 14px;background:#242b3a;color:var(--text)}main{width:min(720px,92%);margin:55px auto}h1{font-size:clamp(38px,8vw,64px);line-height:1.05;margin:10px 0 28px}.eyebrow{letter-spacing:3px;font-size:11px;font-weight:bold}.panel{padding:clamp(16px,4vw,28px);background:var(--panel);border:1px solid #f2c66d55;border-radius:22px;box-shadow:0 25px 65px #0008}form{display:flex;gap:10px}input{flex:1;min-width:0;padding:14px;border-radius:10px;border:1px solid #ffffff25;background:#0b101a;color:var(--text)}.add{background:linear-gradient(135deg,#ffe49b,#d49a35);color:#211706;font-weight:bold;border:0}.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:22px 0}.stats div{padding:13px;border:1px solid #ffffff20;border-radius:12px}.stats b,.stats small{display:block}.stats b{font-size:25px;color:var(--gold)}.stats small{color:var(--muted)}.listhead{display:flex;justify-content:space-between;align-items:center;gap:10px}.filters{display:flex;gap:5px}.filters button.active{background:var(--gold);color:#211706}ul{list-style:none;padding:0}li{display:flex;align-items:center;gap:10px;padding:13px 2px;border-bottom:1px solid #ffffff20}li .tasktext{flex:1;overflow-wrap:anywhere}li.done .tasktext{text-decoration:line-through;color:var(--muted)}li .actions{display:flex;gap:5px}li .delete{color:#ffaaaa}#emptyState{text-align:center;color:var(--muted);padding:18px}body.light{color-scheme:light;--bg:#f3f4f7;--panel:#fff;--text:#1a1d26;--muted:#687080;background:radial-gradient(ellipse at top,#f7e8c4,transparent 45%),var(--bg)}body.light input{background:#f5f6f8;color:var(--text)}@media(max-width:560px){main{margin:35px auto}form,.listhead{flex-direction:column;align-items:stretch}form button{width:100%}.filters{display:grid;grid-template-columns:repeat(3,1fr)}.filters button{padding:8px 4px;font-size:13px}li{flex-wrap:wrap}}';
  const js = 'const KEY="vip-todo-tasks-v1",THEME="vip-todo-theme-v1";const form=document.getElementById("taskForm"),input=document.getElementById("taskInput"),list=document.getElementById("taskList"),empty=document.getElementById("emptyState"),filters=document.querySelector(".filters"),theme=document.getElementById("themeToggle");let tasks=[],filter="all";try{const v=JSON.parse(localStorage.getItem(KEY)||"[]");tasks=Array.isArray(v)?v.filter(t=>t&&typeof t.id==="string"&&typeof t.text==="string").map(t=>({id:t.id,text:t.text,done:!!t.done})):[]}catch{}function save(){try{localStorage.setItem(KEY,JSON.stringify(tasks))}catch{empty.textContent="Unable to save in this browser."}}function render(){list.replaceChildren();const shown=tasks.filter(t=>filter==="all"||(filter==="active"&&!t.done)||(filter==="completed"&&t.done));shown.forEach(t=>{const li=document.createElement("li");li.className=t.done?"done":"";const cb=document.createElement("input");cb.type="checkbox";cb.checked=t.done;cb.setAttribute("aria-label","Mark completed");cb.addEventListener("change",()=>{t.done=cb.checked;save();render()});const text=document.createElement("span");text.className="tasktext";text.textContent=t.text;const actions=document.createElement("span");actions.className="actions";const edit=document.createElement("button");edit.textContent="Edit";edit.addEventListener("click",()=>{const v=prompt("Edit task",t.text);if(v===null)return;if(!v.trim()){alert("Task cannot be empty");return}t.text=v.trim().slice(0,180);save();render()});const del=document.createElement("button");del.textContent="Delete";del.className="delete";del.addEventListener("click",()=>{tasks=tasks.filter(x=>x.id!==t.id);save();render()});actions.append(edit,del);li.append(cb,text,actions);list.append(li)});empty.hidden=shown.length>0;empty.textContent=shown.length?"":(tasks.length?"No tasks match this filter.":"No tasks yet. Add one above.");const done=tasks.filter(t=>t.done).length;document.getElementById("totalCount").textContent=tasks.length;document.getElementById("completedCount").textContent=done;document.getElementById("activeCount").textContent=tasks.length-done;filters.querySelectorAll("button").forEach(b=>b.classList.toggle("active",b.dataset.filter===filter))}form.addEventListener("submit",e=>{e.preventDefault();const text=input.value.trim();if(!text)return;tasks.unshift({id:crypto.randomUUID?crypto.randomUUID():String(Date.now())+Math.random(),text:text.slice(0,180),done:false});input.value="";save();render();input.focus()});filters.addEventListener("click",e=>{const b=e.target.closest("button[data-filter]");if(b){filter=b.dataset.filter;render()}});function setTheme(v){document.body.classList.toggle("light",v==="light");theme.textContent=v==="light"?"Dark mode":"Light mode";try{localStorage.setItem(THEME,v)}catch{}}theme.addEventListener("click",()=>setTheme(document.body.classList.contains("light")?"dark":"light"));try{setTheme(localStorage.getItem(THEME)==="light"?"light":"dark")}catch{setTheme("dark")}render();';
  const readme = '# ' + title + ' To-Do List\n\nAdd, edit, delete, complete and filter tasks. Task data and theme preference are saved in localStorage. Responsive layout; no external APIs or dependencies.\n\nOpen index.html in a modern browser.\n\nOriginal request: ' + request;
  return [{name:"index.html",path:"index.html",language:"html",content:html},{name:"style.css",path:"style.css",language:"css",content:css},{name:"app.js",path:"app.js",language:"javascript",content:js},{name:"README.md",path:"README.md",language:"markdown",content:readme}];
}


function notesManagerFiles(title: string, request: string): BrowserFile[] {
  const safeTitle = escapeHtml(title);
  const html = `<!doctype html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#f8f7f3"><title>${safeTitle} — Notes</title><link rel="stylesheet" href="style.css"></head>
<body><header class="top"><a class="brand" href="#"><span>✦</span> ${safeTitle}</a><div class="top-actions"><span class="saved" id="saveStatus" aria-live="polite">● Saved on this device</span><button id="themeToggle" class="theme" type="button">☾ Dark mode</button></div></header>
<main class="wrap"><section class="welcome"><div><p class="eyebrow">YOUR PRIVATE SPACE</p><h1>Notes that keep<br><em>your ideas close.</em></h1><p class="sub">Capture thoughts, organize your day, and keep everything on this device.</p></div><div class="total"><strong id="totalCount">0</strong><span>Total notes</span></div></section>
<section class="toolbar"><label class="search">⌕ <input id="searchInput" type="search" placeholder="Search title or note..." aria-label="Search notes"></label><select id="sortSelect" aria-label="Sort notes"><option value="newest">Newest first</option><option value="oldest">Oldest first</option></select><button id="newNoteBtn" class="primary" type="button">＋ New note</button></section>
<section class="editor" id="editor" hidden><div class="editor-head"><h2 id="editorHeading">Create a note</h2><button id="closeEditor" class="icon" type="button" aria-label="Close editor">✕</button></div><form id="noteForm"><label>Title<input id="noteTitle" maxlength="100" required placeholder="Give your note a title"></label><label>Note<textarea id="noteBody" rows="5" maxlength="10000" placeholder="Write something worth remembering..."></textarea></label><label>Category<input id="noteCategory" maxlength="40" placeholder="e.g. Personal, Work, Ideas"></label><div class="form-actions"><button id="cancelEdit" class="secondary" type="button">Cancel</button><button class="primary" type="submit">Save note</button></div></form></section>
<div class="section-title"><h2 id="listHeading">All notes</h2><span id="shownCount">0 shown</span></div><section id="notesGrid" class="grid" aria-live="polite"></section><section id="emptyState" class="empty"><div>✧</div><h2>Your page is ready for ideas</h2><p>Create your first note using the button above.</p></section>
<footer>Private by design · Notes stay in this browser <span>✦ VIP</span></footer></main><script src="app.js"></script></body></html>`;
  const css = `:root{font-family:Inter,ui-sans-serif,system-ui,-apple-system,sans-serif;color:#25251f;background:#f8f7f3;--bg:#f8f7f3;--panel:#fff;--text:#25251f;--muted:#858477;--line:#e9e5da;--gold:#bd913d;--gold2:#f1d99d;--shadow:0 18px 50px #51452a12}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);min-height:100vh;transition:background .25s,color .25s}.top{height:72px;padding:0 clamp(18px,6vw,86px);display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid var(--line);background:var(--panel)}.brand{font-weight:850;letter-spacing:.2px;text-decoration:none;color:var(--text)}.brand span{color:var(--gold)}.top-actions{display:flex;align-items:center;gap:18px}.saved{font-size:12px;color:#54805b}.theme,.secondary,.icon{border:1px solid var(--line);background:var(--panel);color:var(--text);border-radius:11px;padding:10px 14px;cursor:pointer}.wrap{width:min(1080px,90%);margin:52px auto 30px}.welcome{display:flex;justify-content:space-between;align-items:end;gap:25px;margin-bottom:35px}.eyebrow{font-size:10px;letter-spacing:3px;font-weight:850;color:var(--gold)}h1{font-size:clamp(38px,6vw,64px);line-height:1.03;letter-spacing:-2.5px;margin:13px 0}.welcome h1 em{font-style:normal;color:var(--gold)}.sub{color:var(--muted);line-height:1.6;margin:0}.total{min-width:132px;padding:17px 20px;background:var(--panel);border:1px solid var(--line);border-radius:17px;box-shadow:var(--shadow)}.total strong,.total span{display:block}.total strong{font-size:32px;color:var(--gold)}.total span{font-size:12px;color:var(--muted)}.toolbar{display:flex;gap:10px;margin-bottom:24px}.search{display:flex;align-items:center;gap:10px;flex:1;min-width:100px;padding:0 14px;background:var(--panel);border:1px solid var(--line);border-radius:12px;color:var(--gold);font-size:23px}.search input{width:100%;border:0;outline:0;background:transparent;color:var(--text);font:inherit;font-size:14px;padding:13px 0}.toolbar select{border:1px solid var(--line);border-radius:12px;background:var(--panel);color:var(--text);padding:0 12px;font:inherit}.primary{border:0;border-radius:12px;background:linear-gradient(135deg,#e9ca83,#bd913d);color:#2a2111;font-weight:800;padding:13px 19px;cursor:pointer;box-shadow:0 7px 18px #bd913d22}.primary:active,.theme:active,.secondary:active{transform:scale(.98)}.editor{background:var(--panel);border:1px solid #bd913d66;border-radius:18px;padding:22px;margin:0 0 28px;box-shadow:var(--shadow);animation:rise .2s ease}.editor-head{display:flex;justify-content:space-between;align-items:center}.editor h2{margin:0 0 15px}.editor form{display:grid;gap:13px}.editor label{display:grid;gap:7px;font-size:13px;font-weight:700;color:var(--muted)}.editor input,.editor textarea{width:100%;padding:12px;border:1px solid var(--line);border-radius:10px;background:var(--bg);color:var(--text);font:inherit;resize:vertical}.form-actions{display:flex;justify-content:flex-end;gap:9px}.section-title{display:flex;justify-content:space-between;align-items:center;margin:28px 0 14px}.section-title h2{font-size:18px;margin:0}.section-title span{font-size:12px;color:var(--muted)}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:15px}.card{position:relative;padding:19px;background:var(--panel);border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow);min-height:190px;display:flex;flex-direction:column;animation:rise .22s ease;transition:transform .18s,border-color .18s}.card:hover{transform:translateY(-3px);border-color:#bd913d88}.card-top{display:flex;justify-content:space-between;align-items:center;gap:8px}.category{font-size:10px;font-weight:800;letter-spacing:.7px;text-transform:uppercase;color:#9a7530;background:#f4ecd9;border-radius:99px;padding:6px 9px}.pin{border:0;background:transparent;color:var(--gold);font-size:18px;cursor:pointer}.card h3{font-size:17px;margin:14px 0 8px;overflow-wrap:anywhere}.card p{white-space:pre-wrap;overflow-wrap:anywhere;color:var(--muted);font-size:13px;line-height:1.6;margin:0 0 18px;flex:1}.card-foot{display:flex;justify-content:space-between;align-items:center;border-top:1px solid var(--line);padding-top:12px;color:var(--muted);font-size:10px}.card-actions{display:flex;gap:6px}.card-actions button{border:1px solid var(--line);background:var(--bg);color:var(--text);border-radius:8px;padding:6px 9px;font-size:11px;cursor:pointer}.card-actions .delete{color:#b4544b}.empty{text-align:center;padding:48px 15px;color:var(--muted)}.empty[hidden]{display:none}.empty div{font-size:35px;color:var(--gold)}.empty h2{color:var(--text);font-size:19px}footer{text-align:center;color:var(--muted);font-size:11px;padding:45px 0 15px}footer span{color:var(--gold);margin-left:8px}@keyframes rise{from{opacity:0;transform:translateY(7px)}to{opacity:1;transform:translateY(0)}}body.dark{color-scheme:dark;--bg:#101114;--panel:#191a1e;--text:#f4f0e6;--muted:#aaa69a;--line:#ffffff18;--gold:#e5bd69;--gold2:#f1d99d;--shadow:0 18px 50px #0005}body.dark .category{background:#3a3020;color:#e5bd69}body.dark .saved{color:#91c49a}@media(max-width:760px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.wrap{margin-top:35px}}@media(max-width:540px){.top{height:62px}.saved{display:none}.wrap{width:92%;margin-top:28px}.welcome{align-items:start}.total{min-width:95px;padding:12px}.total strong{font-size:25px}.toolbar{display:grid;grid-template-columns:1fr 1fr}.search{grid-column:1/-1;min-height:46px}.toolbar select,.toolbar .primary{min-height:44px}.grid{grid-template-columns:1fr}.card{min-height:160px}.welcome h1{font-size:42px}}`;
  const js = `(()=>{const KEY="vip-notes-manager-v1",THEME=KEY+":theme";const $=id=>document.getElementById(id);const form=$("noteForm"),editor=$("editor"),grid=$("notesGrid");let notes=[],editing=null;try{const raw=JSON.parse(localStorage.getItem(KEY)||"[]");notes=Array.isArray(raw)?raw.filter(n=>n&&typeof n.id==="string"&&typeof n.title==="string"):[]}catch{notes=[]}const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));function persist(){try{localStorage.setItem(KEY,JSON.stringify(notes));$("saveStatus").textContent="● Saved on this device"}catch{$("saveStatus").textContent="Storage full — export your project"}}function openEditor(note){editing=note?.id||null;$("editorHeading").textContent=note?"Edit note":"Create a note";$("noteTitle").value=note?.title||"";$("noteBody").value=note?.body||"";$("noteCategory").value=note?.category||"";editor.hidden=false;$("noteTitle").focus();editor.scrollIntoView({behavior:"smooth",block:"center"})}function closeEditor(){editor.hidden=true;form.reset();editing=null}function dateLabel(t){return new Date(t).toLocaleString(undefined,{dateStyle:"medium",timeStyle:"short"})}function render(){const q=$("searchInput").value.trim().toLowerCase(),sort=$("sortSelect").value;let shown=notes.filter(n=>(n.title+" "+n.body+" "+n.category).toLowerCase().includes(q));shown.sort((a,b)=>(Number(!!b.pinned)-Number(!!a.pinned))||(sort==="oldest"?a.updated-b.updated:b.updated-a.updated));$("totalCount").textContent=notes.length;$("shownCount").textContent=shown.length+" shown";$("listHeading").textContent=q?"Search results":"All notes";grid.innerHTML=shown.map(n=>'<article class="card"><div class="card-top"><span class="category">'+(n.category?esc(n.category):"Uncategorized")+'</span><button class="pin" data-action="pin" data-id="'+esc(n.id)+'" aria-label="'+(n.pinned?"Unpin":"Pin")+' note" title="'+(n.pinned?"Unpin":"Pin")+'">'+(n.pinned?"★":"☆")+'</button></div><h3>'+esc(n.title)+'</h3><p>'+esc(n.body||"No description added.")+'</p><div class="card-foot"><span>'+dateLabel(n.updated)+'</span><div class="card-actions"><button data-action="edit" data-id="'+esc(n.id)+'">Edit</button><button class="delete" data-action="delete" data-id="'+esc(n.id)+'">Delete</button></div></div></article>').join("");$("emptyState").hidden=shown.length>0;$("emptyState").querySelector("h2").textContent=notes.length?"No matching notes":"Your page is ready for ideas";$("emptyState").querySelector("p").textContent=notes.length?"Try another search term.":"Create your first note using the button above."}form.addEventListener("submit",e=>{e.preventDefault();const title=$("noteTitle").value.trim();if(!title){$("noteTitle").focus();return}const now=Date.now(),body=$("noteBody").value.trim(),category=$("noteCategory").value.trim();if(editing){const old=notes.find(n=>n.id===editing);if(old)Object.assign(old,{title,body,category,updated:now})}else notes.unshift({id:crypto.randomUUID?crypto.randomUUID():String(now)+Math.random().toString(36).slice(2),title,body,category,pinned:false,created:now,updated:now});persist();closeEditor();render()});grid.addEventListener("click",e=>{const b=e.target.closest("button[data-action]");if(!b)return;const n=notes.find(x=>x.id===b.dataset.id);if(!n)return;if(b.dataset.action==="edit")openEditor(n);if(b.dataset.action==="pin"){n.pinned=!n.pinned;n.updated=Date.now();persist();render()}if(b.dataset.action==="delete"&&confirm('Delete "'+n.title.replace(/["']/g,"")+'"? This cannot be undone.')){notes=notes.filter(x=>x.id!==n.id);persist();render()}});$("newNoteBtn").addEventListener("click",()=>openEditor());$("closeEditor").addEventListener("click",closeEditor);$("cancelEdit").addEventListener("click",closeEditor);$("searchInput").addEventListener("input",render);$("sortSelect").addEventListener("change",render);function setTheme(v){document.body.classList.toggle("dark",v==="dark");$("themeToggle").textContent=v==="dark"?"☼ Light mode":"☾ Dark mode";try{localStorage.setItem(THEME,v)}catch{}}$("themeToggle").addEventListener("click",()=>setTheme(document.body.classList.contains("dark")?"light":"dark"));let theme="light";try{theme=localStorage.getItem(THEME)||"light"}catch{}setTheme(theme);render()})();`;
  const readme = `# ${title} — Premium Notes Manager

A complete offline-friendly notes application built with plain HTML, CSS and JavaScript.

## Features
- Create and edit notes with title, description and category
- Delete notes after a confirmation prompt
- Search across title, content and category
- Pin and unpin important notes
- Sort by newest or oldest (pinned notes stay at the top)
- Automatic localStorage saving and restore after refresh
- Light and dark themes with saved preference
- Responsive premium white-and-gold interface

## Run
Open index.html in a modern browser. No API, login, external service, package installation or internet connection is required. Notes are stored in this browser local storage; clearing browser site data will remove them, so export/backup important information.

## Original request
${request}
`;
  return [{name:"index.html",path:"index.html",language:"html",content:html},{name:"style.css",path:"style.css",language:"css",content:css},{name:"app.js",path:"app.js",language:"javascript",content:js},{name:"README.md",path:"README.md",language:"markdown",content:readme}];
}


function allInOneFiles(title: string, request: string): BrowserFile[] {
  const tools = [
    { id: "calculator", label: "Calculator", files: calculatorFiles(title, request) },
    { id: "tasks", label: "To-Do", files: todoFiles(title, request) },
    { id: "notes", label: "Notes", files: notesManagerFiles(title, request) }
  ];
  const escapeAttribute = (value: string) => value.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const frames = tools.map(tool => {
    const html = tool.files.find(file => file.name === "index.html")!.content;
    const css = tool.files.find(file => file.name === "style.css")!.content;
    const js = tool.files.find(file => file.name === "app.js")!.content;
    const embedded = html.replace('<link rel="stylesheet" href="style.css">', "<style>" + css + "</style>")
      .replace('<script src="app.js"></script>', "<script>" + js + "<" + "/script>");
    return { id: tool.id, label: tool.label, srcdoc: escapeAttribute(embedded) };
  });
  const html = '<!doctype html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#090909"><title>' + escapeHtml(title) + ' — All-in-One</title><link rel="stylesheet" href="style.css"></head><body><header><a class="brand" href="#">✦ ' + escapeHtml(title) + '</a><button id="theme" type="button">☼ Light mode</button></header><main><section class="hero"><small>YOUR PERSONAL PRODUCTIVITY SPACE</small><h1>One space. Three powerful tools.</h1><p>Calculator, task manager and notes — together in one responsive website.</p></section><nav class="tabs" aria-label="Tools">' + frames.map((f,i)=>'<button type="button" class="tab' + (i===0?' active':'') + '" data-tab="' + f.id + '">' + f.label + '</button>').join("") + '</nav>' + frames.map((f,i)=>'<section class="panel' + (i===0?' active':'') + '" id="panel-' + f.id + '"><iframe title="' + f.label + '" loading="' + (i===0?'eager':'lazy') + '" srcdoc="' + f.srcdoc + '"></iframe></section>').join("") + '<footer>Offline-friendly · Responsive · Your data stays in this browser</footer></main><script src="app.js"></script></body></html>';
  const css = ':root{color-scheme:dark;--bg:#090909;--panel:#121212;--text:#f7f0df;--muted:#b6aa8c;--gold:#edc96e;--line:#d9b45a40}*{box-sizing:border-box}body{margin:0;min-height:100vh;background:radial-gradient(ellipse at 50% -20%,#45330d,transparent 45%),var(--bg);color:var(--text);font:15px system-ui,sans-serif}header{height:66px;padding:0 max(16px,calc((100% - 1050px)/2));display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid var(--line)}.brand{color:var(--gold);font-weight:850;text-decoration:none}.hero,main{width:min(1050px,calc(100% - 28px));margin:25px auto}.hero{padding:25px clamp(16px,4vw,35px);border:1px solid var(--line);border-radius:18px;background:linear-gradient(130deg,#211a0c,#121212)}.hero small{color:var(--gold);font-size:10px;font-weight:800;letter-spacing:2px}.hero h1{font-size:clamp(27px,5vw,42px);margin:10px 0}.hero p{color:var(--muted);margin:0}.tabs{display:flex;gap:8px;margin:18px 0}.tab,#theme{border:1px solid var(--line);border-radius:10px;background:#171717;color:var(--text);padding:10px 17px;font:inherit;cursor:pointer}.tab.active{background:linear-gradient(135deg,#f2d88e,#b98425);color:#1c1508;font-weight:800}.panel{display:none;border:1px solid var(--line);border-radius:16px;overflow:hidden;background:var(--panel)}.panel.active{display:block}.panel iframe{display:block;width:100%;height:780px;border:0;background:#090b12}footer{text-align:center;color:var(--muted);font-size:11px;padding:20px}@media(max-width:600px){.hero,main{margin:14px auto}.tabs{display:grid;grid-template-columns:repeat(3,1fr)}.tab{padding:10px 5px;font-size:13px}.panel iframe{height:850px}header{padding:0 14px}}body.light{color-scheme:light;--bg:#f2f2f2;--panel:#fff;--text:#1b1b1b;--muted:#666;background:radial-gradient(ellipse at 50% -20%,#f6e6c2,transparent 45%),var(--bg)}body.light .hero{background:linear-gradient(130deg,#fff8e8,#fff)}body.light .tab,body.light #theme{background:#fff;color:#222}body.light .tab.active{background:linear-gradient(135deg,#f2d88e,#b98425);color:#1c1508}';
  const js = 'const buttons=[...document.querySelectorAll("[data-tab]")];buttons.forEach(button=>button.addEventListener("click",()=>{buttons.forEach(x=>x.classList.toggle("active",x===button));document.querySelectorAll(".panel").forEach(panel=>panel.classList.toggle("active",panel.id==="panel-"+button.dataset.tab))}));const key="vip-all-in-one-shell-theme";function setTheme(value){document.body.classList.toggle("light",value==="light");document.getElementById("theme").textContent=value==="light"?"☾ Dark mode":"☼ Light mode";try{localStorage.setItem(key,value)}catch{}}let theme="dark";try{theme=localStorage.getItem(key)||"dark"}catch{}setTheme(theme);document.getElementById("theme").addEventListener("click",()=>setTheme(document.body.classList.contains("light")?"dark":"light"));';
  const readme = '# ' + title + ' — All-in-One\n\nOne website containing three separate working tools: Calculator, To-Do Manager and Notes Manager.\n\nEach tool includes its own complete HTML, CSS and JavaScript inside an isolated embedded workspace. Calculator supports arithmetic and keyboard input. To-Do supports add/edit/delete/complete/search/filter. Notes supports create/edit/delete/search/pin/sort. Each tool saves its own data in browser localStorage. The shell has responsive tabs and a theme switch. No external APIs or libraries are required.\n\nOpen index.html in a modern browser. Internet is not needed after the files are saved.\n\nOriginal request:\n' + request;
  return [
    {name:"index.html",path:"index.html",language:"html",content:html},
    {name:"style.css",path:"style.css",language:"css",content:css},
    {name:"app.js",path:"app.js",language:"javascript",content:js},
    {name:"README.md",path:"README.md",language:"markdown",content:readme}
  ];
}

export function generateBrowserWebsite(projectName: string, request: string): BrowserFile[] {
  const title = (projectName.trim() || "My Website").replace(/[<>]/g, "").slice(0, 60);
  const description = escapeHtml(request).slice(0, 400);
  const hasCalculator = /\b(calculator|calculater|calc)\b/i.test(request);
  const hasTasks = /\b(to.?do|task list|task manager)\b/i.test(request);
  const hasNotes = /\b(notes?\s*(manager|app|organizer)?|note.?taking)\b/i.test(request);
  if (hasCalculator && hasTasks && hasNotes) return allInOneFiles(title, request);
  if (hasCalculator) return calculatorFiles(title, request);
  if (/\b(to.?do|task list|task manager)\b/i.test(request)) return todoFiles(title, request);
  if (/\b(notes?\s*(manager|app|organizer)?|note.?taking)\b/i.test(request)) return notesManagerFiles(title, request);
  return [
    { name: "index.html", path: "index.html", language: "html", content: '<!doctype html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + escapeHtml(title) + '</title><link rel="stylesheet" href="style.css"></head><body><header><strong>' + escapeHtml(title) + '</strong><nav><a href="#features">Features</a><a href="#about">About</a></nav></header><main><section class="hero"><small>YOUR IDEA, BUILT</small><h1>' + escapeHtml(title) + '</h1><p>' + description + '</p><a class="cta" href="#features">Explore</a></section><section id="features" class="cards"><article><h2>Simple</h2><p>Clear and easy to use.</p></article><article><h2>Responsive</h2><p>Designed for mobile and desktop.</p></article><article><h2>Customizable</h2><p>Edit these source files.</p></article></section><section id="about"><h2>About</h2><p>Created in your browser workspace.</p></section></main><footer>© ' + escapeHtml(title) + '</footer><script src="app.js"></script></body></html>' },
    { name: "style.css", path: "style.css", language: "css", content: ':root{font-family:system-ui,sans-serif;color:#f8f3e7;background:#090b10}*{box-sizing:border-box}body{margin:0}header{height:68px;padding:0 7%;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #ffffff22}header strong{color:#f0c45d;font-size:20px}nav{display:flex;gap:20px}a{color:inherit;text-decoration:none}.hero{min-height:420px;padding:90px 8%;background:radial-gradient(circle at 80% 20%,#59421d,transparent 44%),#101522}.hero small{color:#f0c45d;letter-spacing:3px}.hero h1{font-size:clamp(40px,8vw,76px);margin:18px 0}.hero p{max-width:620px;color:#c5ccda;line-height:1.7}.cta{display:inline-block;margin-top:20px;padding:13px 22px;border-radius:9px;background:#f0c45d;color:#17130a;font-weight:800}.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;padding:60px 8%}.cards article,#about{padding:24px;border:1px solid #ffffff24;border-radius:14px;background:#131a27}.cards p,#about p{color:#aeb8c9;line-height:1.6}#about{margin:0 8% 60px}footer{text-align:center;padding:24px;color:#929cad}@media(max-width:650px){.cards{grid-template-columns:1fr;padding:35px 6%}.hero{padding:65px 6%}header{padding:0 6%}}' },
    { name: "app.js", path: "app.js", language: "javascript", content: 'console.info("Website ready");' },
    { name: "README.md", path: "README.md", language: "markdown", content: "# " + title + "\n\nResponsive website starter generated in browser.\n\nOpen index.html in a browser.\n\nOriginal request: " + request }
  ];
}
