import { useEffect, useMemo, useState } from "react";
import CodeMirror from "@uiw/react-codemirror";
import RequirementsInterview from "./RequirementsInterview";
import { oneDark } from "@codemirror/theme-one-dark";
import { html } from "@codemirror/lang-html";
import { javascript } from "@codemirror/lang-javascript";
import { css } from "@codemirror/lang-css";
import { python } from "@codemirror/lang-python";
import { json } from "@codemirror/lang-json";
import { Activity, Bot, ChevronDown, ChevronRight, Code2, Download, FileCode2, Folder, FolderPlus, Github, Globe2, LayoutDashboard, Menu, Play, Plus, RefreshCw, Search, Settings2, Smartphone, Sparkles, TerminalSquare } from "lucide-react";

type FileItem = { name: string; path: string; language: string; content: string };
type Target = "web" | "python" | "android" | "fullstack" | "desktop";
type AssistAction = "explain" | "analyze" | "debug" | "dependencies";
type Project = { name: string; path: string; file_count: number };
const ENGINE = "http://127.0.0.1:8765";
const STORAGE_KEY = "my-own-ai-code-studio-v2";
const starterFiles: FileItem[] = [
  { name: "index.html", path: "src/index.html", language: "html", content: '<main class="hero">\n  <h1>Hello, Code Studio</h1>\n  <p>Your project starts here.</p>\n</main>' },
  { name: "app.js", path: "src/app.js", language: "javascript", content: 'const greeting = "Hello from your workspace";\nconsole.log(greeting);' },
  { name: "style.css", path: "src/style.css", language: "css", content: 'body {\n  margin: 0;\n  font-family: system-ui, sans-serif;\n  background: #090b10;\n  color: #f5f7fb;\n}' }
];
const languageFor = (path: string) => path.endsWith(".py") ? "python" : path.endsWith(".css") ? "css" : path.endsWith(".html") || path.endsWith(".htm") ? "html" : path.endsWith(".json") ? "json" : "javascript";
const extFor = (lang: string) => lang === "html" ? [html()] : lang === "javascript" ? [javascript()] : lang === "css" ? [css()] : lang === "python" ? [python()] : lang === "json" ? [json()] : [];

function readDraft() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const saved = JSON.parse(raw) as { files?: FileItem[]; project?: string; projectContext?: string };
      if (Array.isArray(saved.files) && saved.files.length) return { files: saved.files, project: saved.project || "My First Project", projectContext: saved.projectContext || "" };
    }
  } catch { /* Ignore an invalid local draft and start with a clean workspace. */ }
  return { files: starterFiles, project: "My First Project", projectContext: "" };
}

export default function App() {
  const [draft] = useState(readDraft);
  const [files, setFiles] = useState<FileItem[]>(draft.files);
  const [activePath, setActivePath] = useState(draft.files[0].path);
  const [code, setCode] = useState(draft.files[0].content);
  const [project, setProject] = useState(draft.project);
  const [projectContext, setProjectContext] = useState(draft.projectContext);
  const [projects, setProjects] = useState<Project[]>([]);
  const [prompt, setPrompt] = useState("");
  const [target, setTarget] = useState<Target>("web");
  const [mode, setMode] = useState<"create" | "modify">("create");
  const [assistAction, setAssistAction] = useState<AssistAction>("analyze");
  const [aiReply, setAiReply] = useState("Write what you want to build. The request is sent only to the local model configured on your own device.");
  const [busy, setBusy] = useState(false);
  const [showAi, setShowAi] = useState(true);
  const [showFiles, setShowFiles] = useState(true);
  const [preview, setPreview] = useState(false);
  const [engine, setEngine] = useState("Checking local engine…");
  const active = files.find(f => f.path === activePath) ?? files[0];
  const groups = useMemo(() => files.reduce<Record<string, FileItem[]>>((acc, file) => {
    const group = file.path.includes("/") ? file.path.split("/")[0] : "root";
    (acc[group] ??= []).push(file);
    return acc;
  }, {}), [files]);

  useEffect(() => {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify({ files, project, projectContext })); } catch { setAiReply("Browser storage is full. Save your project to the local engine."); }
  }, [files, project, projectContext]);

  async function api(path: string, init?: RequestInit, timeoutMs = 30000) {
    const response = await fetch(`${ENGINE}${path}`, { ...init, signal: AbortSignal.timeout(timeoutMs) });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
    return data;
  }
  async function refreshProjects() {
    const data = await api("/projects");
    setProjects(data.projects || []);
  }
  async function checkEngine() {
    try {
      const data = await api("/health");
      setEngine(data.model_ready ? "Local engine + model ready" : "Engine connected · model not loaded");
      await refreshProjects();
    } catch { setEngine("Local engine disconnected"); }
  }
  useEffect(() => { void checkEngine(); }, []);

  async function createProject() {
    const name = project.trim();
    if (!name) { setAiReply("Enter a project name first."); return; }
    setBusy(true);
    try {
      const data = await api("/projects", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name }) });
      setProject(data.name);
      setFiles([]);
      setProjectContext("");
      setActivePath("");
      setCode("");
      await refreshProjects();
      setAiReply(`Workspace “${data.name}” created. Describe the app and choose Build project.`);
    } catch (e) { setAiReply(e instanceof Error ? e.message : "Could not create the project."); }
    finally { setBusy(false); }
  }
  async function loadProject(name: string) {
    if (!name) return;
    setBusy(true);
    try {
      const [data, contextData] = await Promise.all([api(`/projects/${encodeURIComponent(name)}/files`), api(`/projects/${encodeURIComponent(name)}/context`)]);
      const loaded: FileItem[] = data.files.filter((file: { path: string }) => file.path !== ".studio-context.md").map((file: { path: string; content: string }) => ({ name: file.path.split("/").pop() || file.path, path: file.path, language: languageFor(file.path), content: file.content }));
      setProject(data.project_name);
      setProjectContext(contextData.content || "");
      setFiles(loaded);
      setActivePath(loaded[0]?.path || "");
      setCode(loaded[0]?.content || "");
      setMode("modify");
      setAiReply(`Loaded ${data.file_count} files from “${data.project_name}”. You can edit them or ask the local AI to improve this project.`);
      if (window.matchMedia("(max-width: 600px)").matches) setShowFiles(true);
    } catch (e) { setAiReply(e instanceof Error ? e.message : "Could not load the project."); }
    finally { setBusy(false); }
  }
  async function saveProject() {
    const current = files.map(f => f.path === activePath ? { ...f, content: code } : f);
    if (!current.length) { setAiReply("There are no files to save yet. Build a project first."); return; }
    setBusy(true);
    try {
      const data = await api(`/projects/${encodeURIComponent(project)}/files`, {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ files: current.map(({ path, content }) => ({ path, content })) })
      });
      await api(`/projects/${encodeURIComponent(project)}/context`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ content: projectContext }) });
      setFiles(current);
      setMode("modify");
      await refreshProjects();
      setAiReply(`Saved ${data.file_count} files (${Math.ceil(data.total_bytes / 1024)} KB) in local project “${project}”.`);
    } catch (e) { setAiReply(e instanceof Error ? e.message : "Could not save the project."); }
    finally { setBusy(false); }
  }
  async function generateProject() {
    if (prompt.trim().length < 8) { setAiReply("Describe your application in at least 8 characters."); return; }
    if (mode === "modify" && !files.length) { setAiReply("Load a saved project before using Improve project."); return; }
    setBusy(true);
    setAiReply(mode === "modify" ? "Reviewing the existing files and preparing project changes with your local model…" : "Planning your application and generating multiple files with your local model…");
    try {
      const data = await api("/generate-project", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt, project_name: project, target, mode, project_context: projectContext, existing_files: files.map(f => ({ path: f.path, content: f.path === activePath ? code : f.content })) })
      }, 250000);
      const generated: FileItem[] = data.files.map((file: { path: string; content: string }) => ({ name: file.path.split("/").pop() || file.path, path: file.path, language: languageFor(file.path), content: file.content }));
      setFiles(generated);
      setActivePath(generated[0].path);
      setCode(generated[0].content);
      setProject(data.project_name || project);
      setMode("modify");
      setAiReply(`Prepared ${data.file_count} files (${Math.ceil(data.total_bytes / 1024)} KB). ${data.summary} These changes are not saved yet—review them, then tap Save project locally.`);
      setPrompt("");
    } catch (e) { setAiReply(e instanceof Error ? e.message : "Could not generate the project."); }
    finally { setBusy(false); }
  }
  async function askAssistant() {
    if (!prompt.trim()) { setAiReply("Enter a question or describe the problem first."); return; }
    if (!files.length) { setAiReply("Open or generate a project first."); return; }
    setBusy(true);
    setAiReply("The local model is reviewing your project context…");
    try {
      const data = await api("/assist", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: assistAction, prompt, target, project_context: projectContext, files: files.map(f => ({ path: f.path, content: f.path === activePath ? code : f.content })) })
      }, 250000);
      setAiReply(data.answer);
      setPrompt("");
    } catch (e) { setAiReply(e instanceof Error ? e.message : "Project assistance failed."); }
    finally { setBusy(false); }
  }
  async function exportProject() {
    if (!files.length) { setAiReply("There are no project files to export."); return; }
    setBusy(true);
    try {
      const current = files.map(f => f.path === activePath ? { ...f, content: code } : f);
      await api(`/projects/${encodeURIComponent(project)}/files`, {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ files: current.map(({ path, content }) => ({ path, content })) })
      });
      await api(`/projects/${encodeURIComponent(project)}/context`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ content: projectContext }) });
      const response = await fetch(`${ENGINE}/projects/${encodeURIComponent(project)}/export`, { signal: AbortSignal.timeout(30000) });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || "Export failed. Save the project locally first.");
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `${project.replace(/[^A-Za-z0-9._-]/g, "-") || "project"}.zip`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      setAiReply("Project ZIP exported. You can keep a backup or upload the archive contents to a GitHub repository.");
    } catch (e) { setAiReply(e instanceof Error ? e.message : "Could not export the project."); }
    finally { setBusy(false); }
  }
  async function editCurrentFile() {
    if (!prompt.trim() || !active) return;
    setBusy(true);
    try {
      const data = await api("/generate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ prompt, language: active.language, current_file: active.path, current_code: code }) }, 250000);
      setCode(data.code);
      setAiReply("The local model returned an updated file. Review it, then save the project.");
      setPrompt("");
    } catch (e) { setAiReply(e instanceof Error ? e.message : "Could not edit this file."); }
    finally { setBusy(false); }
  }
  function selectFile(file: FileItem) {
    setActivePath(file.path); setCode(file.content);
    if (window.matchMedia("(max-width: 600px)").matches) setShowFiles(false);
  }
  function saveDraft() {
    setFiles(old => old.map(f => f.path === activePath ? { ...f, content: code } : f));
    setAiReply("Current file saved in this browser draft. Use Save project locally to persist it to your device workspace.");
  }
  function addFile() {
    const name = window.prompt("New file path (example: src/new.ts)");
    if (!name?.trim()) return;
    const path = name.trim().replace(/^\/+/, "");
    if (files.some(f => f.path === path)) { setAiReply("A file with that path already exists."); return; }
    if (path.split("/").some(part => !part || part === "." || part === "..")) { setAiReply("Use a safe relative file path."); return; }
    const file = { name: path.split("/").pop()!, path, language: languageFor(path), content: "" };
    setFiles(old => [...old, file]); setActivePath(path); setCode("");
  }
  const previewDoc = active?.language === "html" ? code : '<main style="font-family:system-ui;padding:24px;color:#111"><h2>Live preview</h2><p>Select an HTML file to preview your page.</p></main>';

  return <div className="app-shell">
    <header className="topbar">
      <button className="icon-btn mobile-only" onClick={() => setShowFiles(v => !v)} aria-label="Toggle files"><Menu size={18}/></button>
      <div className="brand-mark"><Code2 size={19}/></div><div className="brand-copy"><strong>MY OWN<span> / CODE STUDIO</span></strong><small>LOCAL AI · PROJECT WORKSPACE</small></div>
      <div className="top-spacer"/>
      <div className="engine-status"><span className={engine.includes("ready") || engine.includes("connected") ? "status-dot online" : "status-dot"}/><span>{engine}</span><button onClick={() => void checkEngine()} aria-label="Refresh connection"><RefreshCw size={14}/></button></div>
      <a className="github-link" href="https://github.com/myrules3377/Website-" target="_blank" rel="noreferrer"><Github size={16}/> GitHub</a>
    </header>
    <div className="workspace">
      <aside className="activity-rail"><button className="rail-active" aria-label="Workspace"><LayoutDashboard/></button><button aria-label="Search"><Search/></button><button aria-label="AI assistant" onClick={() => setShowAi(v => !v)}><Sparkles/></button><div className="rail-bottom"><button aria-label="Settings"><Settings2/></button></div></aside>
      {showFiles && <aside className="file-sidebar">
        <div className="side-heading"><span>PROJECT EXPLORER</span><button onClick={addFile} title="New file"><Plus size={16}/></button></div>
        <div className="project-row"><ChevronDown size={14}/><Folder size={15}/><input value={project} onChange={e => setProject(e.target.value)} aria-label="Project name"/></div>
        <div className="project-actions"><button onClick={() => void createProject()} disabled={busy}><FolderPlus size={14}/> New project</button><button onClick={() => void refreshProjects()} disabled={busy}><RefreshCw size={13}/> Refresh</button></div>
        <select className="project-picker" value="" onChange={e => void loadProject(e.target.value)} aria-label="Load saved project"><option value="">Open saved project…</option>{projects.map(item => <option key={item.path} value={item.name}>{item.name} ({item.file_count})</option>)}</select>
        {Object.entries(groups).map(([group, items]) => <div className="file-group" key={group}><div className="group-label"><ChevronRight size={13}/>{group.toUpperCase()}</div>{items.map(file => <button key={file.path} onClick={() => selectFile(file)} className={activePath === file.path ? "file-row selected" : "file-row"}><FileCode2 size={15}/>{file.name}</button>)}</div>)}
        <button className="new-file" onClick={addFile}><FolderPlus size={15}/> New file</button>
        <div className="sidebar-foot"><Activity size={14}/> Private local workspace</div>
      </aside>}
      <main className="main-area">
        <div className="project-toolbar"><div className="crumb"><span>{project}</span><span>/</span><b>{active?.name || "No file selected"}</b></div><div className="toolbar-actions"><button className="subtle-btn" onClick={saveDraft} disabled={!active}>Save draft</button><button className="subtle-btn" onClick={() => void exportProject()} disabled={busy || !files.length}><Download size={14}/> Export ZIP</button><button className="primary-btn" onClick={() => void saveProject()} disabled={busy || !files.length}><Play size={14}/> Save project locally</button></div></div>
        <div className="editor-tabs"><div className="tab-active"><FileCode2 size={14}/>{active?.name || "Workspace"}<span className="tab-close">●</span></div><button className="tab-add" onClick={addFile}><Plus size={15}/></button><div className="tab-fill"/><button className="icon-btn" onClick={() => setPreview(v => !v)} title="Toggle preview"><Globe2 size={16}/></button></div>
        <div className={preview ? "editor-preview split" : "editor-preview"}><section className="editor-pane"><div className="pane-label"><span>{active?.path || "Create or open a project to start"}</span><span>{active?.language.toUpperCase() || "CODE"} · UTF-8</span></div>{active ? <CodeMirror value={code} height="100%" theme={oneDark} extensions={extFor(active.language)} onChange={setCode} basicSetup={{ lineNumbers: true, foldGutter: true, highlightActiveLine: true, autocompletion: true }}/> : <div className="empty-workspace"><Code2 size={34}/><h2>Your workspace is ready</h2><p>Create a project or describe an app to let your local AI build the starter files.</p></div>}</section>
          {preview && <section className="preview-pane"><div className="pane-label"><span><Globe2 size={13}/> LIVE PREVIEW</span><span>HTML</span></div><iframe title="Website preview" sandbox="allow-scripts" srcDoc={previewDoc}/></section>}</div>
        <div className="bottom-panel"><div className="panel-title"><TerminalSquare size={14}/> AI WORKBENCH <span className="muted">· {mode === "modify" ? "Project modification" : "New project"}</span><button onClick={() => setShowAi(v => !v)}>{showAi ? "Hide assistant" : "Show assistant"}</button></div>{showAi && <div className="assistant-panel"><div className="assistant-head"><div className="ai-icon"><Bot size={17}/></div><div><strong>Local Mini AI · Project Builder</strong><small>{engine}</small></div><span className="local-pill">ON-DEVICE MODEL</span></div><p>{aiReply}</p><details className="context-details"><summary>Project memory & knowledge examples</summary><textarea value={projectContext} onChange={e => setProjectContext(e.target.value)} placeholder="Add project rules, architecture decisions, preferred libraries, coding conventions, or short examples the local AI should consider for this project…"/></details><div className="prompt-controls"><label htmlFor="target-type">Project type</label><select id="target-type" value={target} onChange={e => setTarget(e.target.value as Target)}><option value="web">Web application</option><option value="python">Python application</option><option value="android">Android · Kotlin</option><option value="fullstack">Full-stack application</option><option value="desktop">Desktop application</option></select><label htmlFor="build-mode">Action</label><select id="build-mode" value={mode} onChange={e => setMode(e.target.value as "create" | "modify")}><option value="create">Build new project</option><option value="modify">Improve loaded project</option></select><label htmlFor="assist-mode">Review</label><select id="assist-mode" value={assistAction} onChange={e => setAssistAction(e.target.value as AssistAction)}><option value="analyze">Analyze project</option><option value="explain">Explain code</option><option value="debug">Debug project</option><option value="dependencies">Dependency review</option></select></div><RequirementsInterview idea={prompt} target={target} disabled={busy} onApply={setPrompt}/><div className="prompt-row"><textarea value={prompt} onChange={e => setPrompt(e.target.value)} placeholder="Example: Build a modern student task manager with login screen, dashboard, task list and local data storage…"/><div className="prompt-buttons"><button className="primary-btn" onClick={() => void generateProject()} disabled={busy}>{busy ? "Working…" : <><Sparkles size={14}/>{mode === "modify" ? "Improve project" : "Build project"}</>}</button><button className="subtle-btn" onClick={() => void editCurrentFile()} disabled={busy || !active}>Edit current file</button><button className="subtle-btn" onClick={() => void askAssistant()} disabled={busy || !files.length}>Ask AI</button></div></div></div>}</div>
      </main>
    </div>
    <footer className="statusbar"><span>● Phase 2 · Advanced Project Builder</span><span><Smartphone size={12}/> Mobile-first</span><span>UTF-8</span><span className="status-spacer"/><button onClick={() => void checkEngine()}>Check local engine</button></footer>
  </div>;
}
