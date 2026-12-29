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

export function generateBrowserWebsite(projectName: string, request: string): BrowserFile[] {
  const title = (projectName.trim() || "My Website").replace(/[<>]/g, "").slice(0, 60);
  const description = escapeHtml(request).slice(0, 400);
  if (/\b(calculator|calculater|calc)\b/i.test(request)) return calculatorFiles(title, request);
  if (/\b(to.?do|task list|task manager)\b/i.test(request)) return todoFiles(title, request);
  return [
    { name: "index.html", path: "index.html", language: "html", content: '<!doctype html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + escapeHtml(title) + '</title><link rel="stylesheet" href="style.css"></head><body><header><strong>' + escapeHtml(title) + '</strong><nav><a href="#features">Features</a><a href="#about">About</a></nav></header><main><section class="hero"><small>YOUR IDEA, BUILT</small><h1>' + escapeHtml(title) + '</h1><p>' + description + '</p><a class="cta" href="#features">Explore</a></section><section id="features" class="cards"><article><h2>Simple</h2><p>Clear and easy to use.</p></article><article><h2>Responsive</h2><p>Designed for mobile and desktop.</p></article><article><h2>Customizable</h2><p>Edit these source files.</p></article></section><section id="about"><h2>About</h2><p>Created in your browser workspace.</p></section></main><footer>© ' + escapeHtml(title) + '</footer><script src="app.js"></script></body></html>' },
    { name: "style.css", path: "style.css", language: "css", content: ':root{font-family:system-ui,sans-serif;color:#f8f3e7;background:#090b10}*{box-sizing:border-box}body{margin:0}header{height:68px;padding:0 7%;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #ffffff22}header strong{color:#f0c45d;font-size:20px}nav{display:flex;gap:20px}a{color:inherit;text-decoration:none}.hero{min-height:420px;padding:90px 8%;background:radial-gradient(circle at 80% 20%,#59421d,transparent 44%),#101522}.hero small{color:#f0c45d;letter-spacing:3px}.hero h1{font-size:clamp(40px,8vw,76px);margin:18px 0}.hero p{max-width:620px;color:#c5ccda;line-height:1.7}.cta{display:inline-block;margin-top:20px;padding:13px 22px;border-radius:9px;background:#f0c45d;color:#17130a;font-weight:800}.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;padding:60px 8%}.cards article,#about{padding:24px;border:1px solid #ffffff24;border-radius:14px;background:#131a27}.cards p,#about p{color:#aeb8c9;line-height:1.6}#about{margin:0 8% 60px}footer{text-align:center;padding:24px;color:#929cad}@media(max-width:650px){.cards{grid-template-columns:1fr;padding:35px 6%}.hero{padding:65px 6%}header{padding:0 6%}}' },
    { name: "app.js", path: "app.js", language: "javascript", content: 'console.info("Website ready");' },
    { name: "README.md", path: "README.md", language: "markdown", content: "# " + title + "\n\nResponsive website starter generated in browser.\n\nOpen index.html in a browser.\n\nOriginal request: " + request }
  ];
}
