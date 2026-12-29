import { useMemo, useState } from "react";
import CodeMirror from "@uiw/react-codemirror";
import { oneDark } from "@codemirror/theme-one-dark";
import { html } from "@codemirror/lang-html";
import { javascript } from "@codemirror/lang-javascript";
import { css } from "@codemirror/lang-css";
import { python } from "@codemirror/lang-python";
import { json } from "@codemirror/lang-json";
import { Activity, Bot, ChevronDown, ChevronRight, Code2, FileCode2, Folder, FolderPlus, Github, Globe2, LayoutDashboard, Menu, Play, Plus, Search, Settings2, Smartphone, Sparkles, TerminalSquare } from "lucide-react";

type FileItem = { name: string; path: string; language: string; content: string };
const starterFiles: FileItem[] = [
  { name: "index.html", path: "src/index.html", language: "html", content: '<main class="hero">\n  <h1>Hello, Code Studio</h1>\n  <p>Your project starts here.</p>\n</main>' },
  { name: "app.js", path: "src/app.js", language: "javascript", content: 'const greeting = "Hello from your workspace";\nconsole.log(greeting);' },
  { name: "style.css", path: "src/style.css", language: "css", content: 'body {\n  margin: 0;\n  font-family: system-ui, sans-serif;\n  background: #090b10;\n  color: #f5f7fb;\n}' },
  { name: "main.py", path: "python/main.py", language: "python", content: 'def main():\n    print("Hello from Python")\n\nif __name__ == "__main__":\n    main()' }
];
const extFor = (lang: string) => lang === "html" ? [html()] : lang === "javascript" ? [javascript()] : lang === "css" ? [css()] : lang === "python" ? [python()] : lang === "json" ? [json()] : [];

export default function App() {
  const [files, setFiles] = useState(starterFiles);
  const [activePath, setActivePath] = useState(starterFiles[0].path);
  const [code, setCode] = useState(starterFiles[0].content);
  const [project, setProject] = useState("My First Project");
  const [prompt, setPrompt] = useState("");
  const [aiReply, setAiReply] = useState("Your local coding assistant is ready to connect. Start the local engine to enable generation.");
  const [busy, setBusy] = useState(false);
  const [showAi, setShowAi] = useState(true);
  const [showFiles, setShowFiles] = useState(true);
  const [preview, setPreview] = useState(false);
  const [engine, setEngine] = useState("Checking local engine…");
  const active = files.find(f => f.path === activePath) ?? files[0];
  const groups = useMemo(() => files.reduce<Record<string, FileItem[]>>((acc, file) => {
    const group = file.path.split("/")[0]; (acc[group] ??= []).push(file); return acc;
  }, {}), [files]);

  async function checkEngine() {
    try {
      const res = await fetch("http://127.0.0.1:8765/health", { signal: AbortSignal.timeout(1800) });
      if (!res.ok) throw new Error("offline");
      const data = await res.json(); setEngine(data.model_ready ? "Local engine + model ready" : "Local engine ready · model not loaded");
    } catch { setEngine("Local engine disconnected"); }
  }
  async function generate() {
    if (!prompt.trim()) return;
    setBusy(true); setAiReply("Sending your instruction to the local engine…");
    try {
      const res = await fetch("http://127.0.0.1:8765/generate", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt, language: active.language, current_file: active.path, current_code: code })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Local generation failed");
      setCode(data.code); setAiReply("Generated locally. Review the changes before saving."); setPrompt("");
    } catch (e) { setAiReply(e instanceof Error ? e.message : "Could not reach the local engine."); }
    finally { setBusy(false); }
  }
  function selectFile(file: FileItem) { setActivePath(file.path); setCode(file.content); if (window.matchMedia("(max-width: 600px)").matches) setShowFiles(false); }
  function saveFile() { setFiles(old => old.map(f => f.path === activePath ? { ...f, content: code } : f)); setAiReply("Saved in this browser session. Connect the local engine to persist files to your workspace."); }
  function addFile() {
    const name = window.prompt("New file name (example: src/new.ts)");
    if (!name?.trim()) return;
    const path = name.trim().replace(/^\/+/, "");
    if (files.some(f => f.path === path)) { setAiReply("A file with that path already exists."); return; }
    const language = path.endsWith(".py") ? "python" : path.endsWith(".css") ? "css" : path.endsWith(".html") ? "html" : path.endsWith(".json") ? "json" : "javascript";
    const file = { name: path.split("/").pop()!, path, language, content: "" };
    setFiles(old => [...old, file]); setActivePath(path); setCode("");
  }
  async function persistFile() {
    try {
      const res = await fetch("http://127.0.0.1:8765/files", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path: activePath, content: code }) });
      const data = await res.json(); if (!res.ok) throw new Error(data.detail || "Save failed");
      setAiReply("File saved to your local workspace.");
    } catch (e) { setAiReply(e instanceof Error ? e.message : "Local save unavailable."); }
  }
  const previewDoc = active.language === "html" ? code : `<main style="font-family:system-ui;padding:24px;background:#fff;color:#111"><h2>Live preview</h2><p>Preview renders HTML files. Select index.html to view your page.</p></main>`;
  return <div className="app-shell">
    <header className="topbar">
      <button className="icon-btn mobile-only" onClick={() => setShowFiles(v => !v)} aria-label="Toggle files"><Menu size={18}/></button>
      <div className="brand-mark"><Code2 size={19}/></div><div className="brand-copy"><strong>WEBSITE<span> / STUDIO</span></strong><small>MY OWN AI CODE STUDIO</small></div>
      <div className="top-spacer"/>
      <div className="engine-status"><span className={engine.includes("ready") ? "status-dot online" : "status-dot"}/><span>{engine}</span><button onClick={checkEngine}>↻</button></div>
      <button className="icon-btn" aria-label="Settings"><Settings2 size={18}/></button>
      <a className="github-link" href="https://github.com/myrules3377/Website-" target="_blank" rel="noreferrer"><Github size={16}/> GitHub</a>
    </header>
    <div className="workspace">
      <aside className="activity-rail"><button className="rail-active" aria-label="Workspace"><LayoutDashboard/></button><button aria-label="Search"><Search/></button><button aria-label="Extensions"><Sparkles/></button><div className="rail-bottom"><button aria-label="Settings"><Settings2/></button></div></aside>
      {showFiles && <aside className="file-sidebar">
        <div className="side-heading"><span>EXPLORER</span><button onClick={addFile} title="New file"><Plus size={16}/></button></div>
        <button className="project-row"><ChevronDown size={14}/><Folder size={15}/><input value={project} onChange={e => setProject(e.target.value)} aria-label="Project name"/></button>
        {Object.entries(groups).map(([group, items]) => <div className="file-group" key={group}><div className="group-label"><ChevronRight size={13}/>{group.toUpperCase()}</div>{items.map(file => <button key={file.path} onClick={() => selectFile(file)} className={activePath === file.path ? "file-row selected" : "file-row"}><FileCode2 size={15}/>{file.name}</button>)}</div>)}
        <button className="new-file" onClick={addFile}><FolderPlus size={15}/> New file</button>
        <div className="sidebar-foot"><Activity size={14}/> Local workspace</div>
      </aside>}
      <main className="main-area">
        <div className="project-toolbar"><div className="crumb"><span>workspace</span><span>/</span><b>{active.name}</b></div><div className="toolbar-actions"><button className="subtle-btn" onClick={saveFile}>Save</button><button className="primary-btn" onClick={persistFile}><Play size={14}/> Save locally</button></div></div>
        <div className="editor-tabs"><div className="tab-active"><FileCode2 size={14}/>{active.name}<span className="tab-close">×</span></div><button className="tab-add" onClick={addFile}><Plus size={15}/></button><div className="tab-fill"/><button className="icon-btn" onClick={() => setPreview(v => !v)} title="Toggle preview"><Globe2 size={16}/></button></div>
        <div className={preview ? "editor-preview split" : "editor-preview"}><section className="editor-pane"><div className="pane-label"><span>{active.path}</span><span>{active.language.toUpperCase()} · UTF-8</span></div><CodeMirror value={code} height="100%" theme={oneDark} extensions={extFor(active.language)} onChange={setCode} basicSetup={{ lineNumbers: true, foldGutter: true, highlightActiveLine: true, autocompletion: true }}/></section>
          {preview && <section className="preview-pane"><div className="pane-label"><span><Globe2 size={13}/> LIVE PREVIEW</span><span>HTML</span></div><iframe title="Website preview" sandbox="allow-scripts" srcDoc={previewDoc}/></section>}</div>
        <div className="bottom-panel"><div className="panel-title"><TerminalSquare size={14}/> OUTPUT <span className="muted">· Ready</span><button onClick={() => setShowAi(v => !v)}>{showAi ? "Hide assistant" : "Show assistant"}</button></div>{showAi && <div className="assistant-panel"><div className="assistant-head"><div className="ai-icon"><Bot size={17}/></div><div><strong>Local Mini AI</strong><small>{engine}</small></div><span className="local-pill">ON-DEVICE</span></div><p>{aiReply}</p><div className="prompt-row"><input value={prompt} onChange={e => setPrompt(e.target.value)} onKeyDown={e => { if (e.key === "Enter") void generate(); }} placeholder="Describe what you want to build or change…"/><button className="primary-btn" onClick={() => void generate()} disabled={busy}>{busy ? "Working…" : <><Sparkles size={14}/> Generate</>}</button></div></div>}</div>
      </main>
    </div>
    <footer className="statusbar"><span>● Phase 1 workspace</span><span><Smartphone size={12}/> Mobile-first</span><span>UTF-8</span><span className="status-spacer"/><button onClick={checkEngine}>Check local engine</button></footer>
  </div>;
}
