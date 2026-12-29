// @ts-nocheck
import { lazy, Suspense, useEffect, useMemo, useState } from "react";
const CodeEditor = lazy(() => import("./CodeEditor"));
import { generateBrowserWebsite } from "./browserGenerator";
import { strToU8, zipSync } from "fflate";
import { Activity, Bot, ChevronDown, ChevronRight, Code2, Crown, Download, FileCode2, Folder, FolderPlus, Github, Globe2, LayoutDashboard, Menu, Play, Plus, RefreshCw, Search, Settings2, Smartphone, Sparkles, TerminalSquare } from "lucide-react";

type FileItem = { name: string; path: string; language: string; content: string };
type Target = "web" | "python" | "android" | "fullstack" | "desktop";
type AssistAction = "explain" | "analyze" | "debug" | "dependencies";
type Project = { name: string; path: string; file_count: number };
type WorkspaceTab = { id: string; name: string };
const DEFAULT_ENGINE = "http://127.0.0.1:8765";
const STORAGE_KEY = "my-own-ai-code-studio-v2";
const starterFiles: FileItem[] = [
  { name: "index.html", path: "src/index.html", language: "html", content: '<main class="hero">\n  <h1>Hello, Code Studio</h1>\n  <p>Your project starts here.</p>\n</main>' },
  { name: "app.js", path: "src/app.js", language: "javascript", content: 'const greeting = "Hello from your workspace";\nconsole.log(greeting);' },
  { name: "style.css", path: "src/style.css", language: "css", content: 'body {\n  margin: 0;\n  font-family: system-ui, sans-serif;\n  background: #090b10;\n  color: #f5f7fb;\n}' }
];
const languageFor = (path: string) => path.endsWith(".py") ? "python" : path.endsWith(".css") ? "css" : path.endsWith(".html") || path.endsWith(".htm") ? "html" : path.endsWith(".json") ? "json" : "javascript";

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
  const [workspaceTabs, setWorkspaceTabs] = useState<WorkspaceTab[]>(() => { try { const saved = JSON.parse(localStorage.getItem(STORAGE_KEY + ":tabs") || "[]"); return Array.isArray(saved) && saved.length ? saved : [{ id: "workspace-1", name: "My First Project" }]; } catch { return [{ id: "workspace-1", name: "My First Project" }]; } });
  const [activeWorkspaceId, setActiveWorkspaceId] = useState(() => { try { return localStorage.getItem(STORAGE_KEY + ":active-tab") || "workspace-1"; } catch { return "workspace-1"; } });
  const [uiLanguage, setUiLanguage] = useState<"roman" | "en" | "ur">(() => (localStorage.getItem("studio-ui-language") as "roman" | "en" | "ur") || "roman");
  const copy = {
    roman: { explorer:"PROJECT EXPLORER", save:"Save draft", export:"Export ZIP", saveLocal:"Save project locally", workbench:"AI WORKBENCH", build:"Build project", improve:"Improve project", edit:"Edit current file", askAI:"Ask AI", working:"Kaam ho raha hai…", language:"Zaban" },
    en: { explorer:"PROJECT EXPLORER", save:"Save draft", export:"Export ZIP", saveLocal:"Save project locally", workbench:"AI WORKBENCH", build:"Build project", improve:"Improve project", edit:"Edit current file", askAI:"Ask AI", working:"Working…", language:"Language" },
    ur: { explorer:"پروجیکٹ ایکسپلورر", save:"ڈرافٹ محفوظ کریں", export:"ZIP برآمد کریں", saveLocal:"پروجیکٹ محفوظ کریں", workbench:"اے آئی ورک بینچ", build:"پروجیکٹ بنائیں", improve:"پروجیکٹ بہتر کریں", edit:"موجودہ فائل میں ترمیم", askAI:"اے آئی سے پوچھیں", working:"کام جاری ہے…", language:"زبان" }
  }[uiLanguage];
  const setLanguage = (value: "roman" | "en" | "ur") => { setUiLanguage(value); localStorage.setItem("studio-ui-language", value); };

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
  const [chatMessages, setChatMessages] = useState<{role:"user"|"assistant";text:string}[]>([]);
  const [showAi, setShowAi] = useState(true);
  const [showFiles, setShowFiles] = useState(true);
  const [preview, setPreview] = useState(false);
  const [engine, setEngine] = useState("Checking engine connection…");
  const [engineBase, setEngineBase] = useState(() => localStorage.getItem("studio-engine-url") || DEFAULT_ENGINE);
  const active = files.find(f => f.path === activePath) ?? files[0];
  const groups = useMemo(() => files.reduce<Record<string, FileItem[]>>((acc, file) => {
    const group = file.path.includes("/") ? file.path.split("/")[0] : "root";
    (acc[group] ??= []).push(file);
    return acc;
  }, {}), [files]);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY + ":workspace:" + activeWorkspaceId, JSON.stringify({ files, activePath, code, project, projectContext, prompt, target, mode, chatMessages }));
      localStorage.setItem(STORAGE_KEY + ":tabs", JSON.stringify(workspaceTabs));
      localStorage.setItem(STORAGE_KEY + ":active-tab", activeWorkspaceId);
      localStorage.setItem(STORAGE_KEY, JSON.stringify({ files, project, projectContext }));
    } catch { setAiReply("Browser storage is full. Save your project to the local engine."); }
  }, [files, activePath, code, project, projectContext, prompt, target, mode, chatMessages, activeWorkspaceId, workspaceTabs]);

  useEffect(() => {
    setWorkspaceTabs(old => {
      const current = old.find(tab => tab.id === activeWorkspaceId);
      if (!current || current.name === (project || "Untitled project")) return old;
      return old.map(tab => tab.id === activeWorkspaceId ? { ...tab, name: project || "Untitled project" } : tab);
    });
  }, [project, activeWorkspaceId]);

  function saveCurrentWorkspaceSnapshot() {
    try {
      localStorage.setItem(STORAGE_KEY + ":workspace:" + activeWorkspaceId, JSON.stringify({ files, activePath, code, project, projectContext, prompt, target, mode, chatMessages }));
    } catch { setAiReply("Browser storage is full. Export this project as ZIP."); }
  }
  function createNewTab() {
    saveCurrentWorkspaceSnapshot();
    const id = "workspace-" + Date.now().toString(36);
    setWorkspaceTabs(old => [...old, { id, name: "New Project" }]);
    setActiveWorkspaceId(id);
    setProject("New Project"); setFiles([]); setProjectContext(""); setActivePath(""); setCode("");
    setPrompt(""); setTarget("web"); setMode("create"); setChatMessages([]);
    setAiReply("New independent workspace ready. Apna prompt likhein aur Build project dabayein.");
    setPreview(false);
  }
  function switchWorkspaceTab(id: string) {
    if (id === activeWorkspaceId) return;
    saveCurrentWorkspaceSnapshot();
    let saved: any = null;
    try { saved = JSON.parse(localStorage.getItem(STORAGE_KEY + ":workspace:" + id) || "null"); } catch { saved = null; }
    setActiveWorkspaceId(id);
    if (saved) {
      setFiles(Array.isArray(saved.files) ? saved.files : []);
      setActivePath(saved.activePath || ""); setCode(saved.code || "");
      setProject(saved.project || "New Project"); setProjectContext(saved.projectContext || "");
      setPrompt(saved.prompt || ""); setTarget(saved.target || "web"); setMode(saved.mode || "create");
      setChatMessages(Array.isArray(saved.chatMessages) ? saved.chatMessages : []);
      setAiReply("Workspace restored. Is project ka data alag محفوظ hai.");
    } else {
      setFiles([]); setActivePath(""); setCode(""); setProject("New Project"); setProjectContext("");
      setPrompt(""); setTarget("web"); setMode("create"); setChatMessages([]);
      setAiReply("New independent workspace ready.");
    }
    setPreview(false);
  }
  function closeWorkspaceTab(id: string) {
    if (workspaceTabs.length <= 1) { setAiReply("Kam az kam ek workspace tab khula rehna chahiye."); return; }
    const remaining = workspaceTabs.filter(tab => tab.id !== id);
    if (id === activeWorkspaceId) {
      const next = remaining.find(tab => tab.id !== id) || remaining[0];
      switchWorkspaceTab(next.id);
    }
    try { localStorage.removeItem(STORAGE_KEY + ":workspace:" + id); } catch {}
    setWorkspaceTabs(remaining);
  }
  async function api(path: string, init?: RequestInit, timeoutMs = 30000) {
    const response = await fetch(`${engineBase.replace(/\/$/, "")}${path}`, { ...init, signal: AbortSignal.timeout(timeoutMs) });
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
      const data = await api("/runtime/status");
      const owned = data.owned_model || {};
      if (data.generation_ready) {
        setEngine("Original model verified · generation ready");
      } else if (owned.ready) {
        setEngine("Original model verified · model server offline");
      } else if (data.compatible_model_server_connected) {
        setEngine("Model server found · owned weights not verified");
      } else {
        setEngine("Engine connected · original model not installed");
      }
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
    const submittedPrompt = prompt.trim();
    setChatMessages(old => [...old, { role: "user", text: submittedPrompt }]);
    setBusy(true);
    setAiReply("Request received. Preparing your project…");
    try {
      // Use deterministic, feature-complete local templates for supported web app types.
      // Do this before the remote starter endpoint, which may otherwise return a generic landing page.
      if (target === "web" && mode === "create" && /\\b(to.?do|task list|task manager|calculator|calculater|calc)\\b/i.test(submittedPrompt)) {
        const generated = generateBrowserWebsite(project, submittedPrompt);
        setFiles(generated);
        setMode("modify");
        setAiReply("A functional browser project template is being written into the editor. Review the generated files and test the features before saving.");
        for (const file of generated) {
          setActivePath(file.path);
          for (let cursor = 0; cursor < file.content.length; cursor += 180) {
            setCode(file.content.slice(0, cursor + 180));
            await new Promise(resolve => window.setTimeout(resolve, 3));
          }
        }
        setActivePath(generated[0].path);
        setCode(generated[0].content);
        setPrompt("");
        return;
      }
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
    } catch (e) {
      if (mode === "create") {
        try {
          const fallback = await api("/engine/project", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ target, project_name: project, prompt, mode: "create" })
          });
          const generated: FileItem[] = fallback.files.map((file: { path: string; content: string }) => ({ name: file.path.split("/").pop() || file.path, path: file.path, language: languageFor(file.path), content: file.content }));
          setFiles(generated);
          setActivePath(generated[0].path);
          setCode(generated[0].content);
          setMode("modify");
          setAiReply(`Offline multi-file starter created: ${fallback.file_count} files. ${fallback.summary} This is a deterministic scaffold, not intelligent AI requirement understanding. Review files, then save the project locally.`);
          setPrompt("");
        } catch (fallbackError) {
          if (target === "web" && mode === "create") {
            const generated = generateBrowserWebsite(project, prompt);
            setFiles(generated); setMode("modify");
            setAiReply("Browser website starter is being written into the editor. This is local starter generation, not a trained AI response.");
            for (const file of generated) {
              setActivePath(file.path);
              for (let cursor = 0; cursor < file.content.length; cursor += 140) {
                setCode(file.content.slice(0, cursor + 140));
                await new Promise(resolve => window.setTimeout(resolve, 6));
              }
            }
            setActivePath(generated[0].path); setCode(generated[0].content); setPrompt("");
          } else {
            setAiReply(fallbackError instanceof Error ? fallbackError.message : (e instanceof Error ? e.message : "Could not generate the project."));
          }
        }
      } else {
        setAiReply(e instanceof Error ? e.message : "Could not generate the project.");
      }
    }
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
  async function validateProject() {
    if (!files.length) { setAiReply("Open or generate a project before checking syntax."); return; }
    setBusy(true);
    setAiReply("Running safe static syntax checks. Project code will not be executed…");
    try {
      const current = files.map(file => ({ path: file.path, content: file.path === activePath ? code : file.content }));
      const data = await api("/validate", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ files: current.map(({ path, content }) => ({ path, content })) })
      });
      const report = (data.checks || []).map((item: { path: string; status: string; message: string }) => `${item.status.toUpperCase()}: ${item.path} — ${item.message}`).join("\\n");
      setAiReply(`Static check complete: ${data.passed} passed, ${data.failed} failed, ${data.skipped} skipped. No code was executed.\\n\\n${report}\\n\\n${data.note}`);
    } catch (e) { setAiReply(e instanceof Error ? e.message : "Static validation failed."); }
    finally { setBusy(false); }
  }
  async function exportProject() {
    if (!files.length) { setAiReply("There are no project files to export."); return; }
    try {
      const current = files.map(file => file.path === activePath ? { ...file, content: code } : file);
      const archive = zipSync(Object.fromEntries(current.map(file => [file.path, strToU8(file.content)])));
      const blob = new Blob([archive.buffer as ArrayBuffer], { type: "application/zip" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a"); link.href = url;
      link.download = (project.replace(/[^A-Za-z0-9._-]/g, "-") || "project") + ".zip";
      document.body.appendChild(link); link.click(); link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 2000);
      setAiReply("ZIP downloaded directly in this browser. " + current.length + " files included.");
    } catch (e) { setAiReply(e instanceof Error ? e.message : "ZIP export failed."); }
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
  const previewFiles = files.map(file => file.path === activePath ? { ...file, content: code } : file);
  const previewHtmlFile = previewFiles.find(file => file.path === activePath && /\.html?$/i.test(file.path))
    || previewFiles.find(file => /(^|\/)index\.html?$/i.test(file.path))
    || previewFiles.find(file => /\.html?$/i.test(file.path));
  const previewCssFile = previewFiles.find(file => /\.css$/i.test(file.path));
  const previewJsFile = previewFiles.find(file => /\.js$/i.test(file.path));
  const previewDoc = previewHtmlFile ? (() => {
    let documentText = previewHtmlFile.content
      .replace(/<link\b[^>]*href=["'][^"']+\.css(?:\?[^"']*)?["'][^>]*>/gi, "")
      .replace(/<script\b[^>]*src=["'][^"']+\.js(?:\?[^"']*)?["'][^>]*>\s*<\/script>/gi, "");
    const styleTag = previewCssFile ? "<style>" + previewCssFile.content.replace(/<\/style/gi, "<\\/style") + "</style>" : "";
    const scriptTag = previewJsFile ? "<script>" + previewJsFile.content.replace(/<\/script/gi, "<\\/script") + "</script>" : "";
    documentText = documentText.includes("</head>") ? documentText.replace("</head>", styleTag + "</head>") : styleTag + documentText;
    documentText = documentText.includes("</body>") ? documentText.replace("</body>", scriptTag + "</body>") : documentText + scriptTag;
    return documentText;
  })() : '<main style="font-family:system-ui;padding:24px;color:#111"><h2>Live preview</h2><p>Add an HTML file to preview your page.</p></main>';

  return <div className="app-shell">
    <header className="topbar">
      <div className="brand-mark vip-mark"><Crown size={20}/><span>VIP</span></div>
      <div className="brand-copy"><strong>MY OWN <i className="vip-word">VIP</i><span> / AI CODE STUDIO</span></strong><small>YOUR PRIVATE DEVELOPMENT WORKSPACE</small></div>
      <div className="top-spacer"/>
      <div className="engine-status"><i className={engine.includes("connected") || engine.includes("ready") ? "status-dot online" : "status-dot"}/><span>{engine}</span><button onClick={() => void checkEngine()} title="Check engine"><RefreshCw size={14}/></button></div>
      <div className="language-control"><span>{copy.language}</span><select value={uiLanguage} onChange={e => setLanguage(e.target.value as "roman" | "en" | "ur")} aria-label="Interface language"><option value="roman">Roman Urdu</option><option value="en">English</option><option value="ur">اردو</option></select></div>
      <button className="new-workspace-top" onClick={createNewTab} title="Open a separate project workspace"><Plus size={15}/> New tab</button>
      <a className="github-link" href="https://github.com/myrules3377/Website-" target="_blank" rel="noreferrer"><Github size={16}/> GitHub</a>
    </header>
    <nav className="workspace-tabs" aria-label="Open project workspaces">
      {workspaceTabs.map(tab => <div className={tab.id === activeWorkspaceId ? "workspace-tab active" : "workspace-tab"} key={tab.id}>
        <button className="workspace-tab-select" onClick={() => switchWorkspaceTab(tab.id)} title={tab.name}><Code2 size={13}/><span>{tab.name}</span></button>
        {workspaceTabs.length > 1 && <button className="workspace-tab-close" onClick={() => closeWorkspaceTab(tab.id)} aria-label={"Close " + tab.name}>×</button>}
      </div>)}
      <button className="workspace-tab-add" onClick={createNewTab} aria-label="New project tab" title="New project tab"><Plus size={15}/></button>
    </nav>
    <div className="workspace">
      {showFiles && <aside className="file-sidebar">
        <div className="side-heading"><span>{copy.explorer}</span><button onClick={addFile} title="Add file"><Plus size={15}/></button></div>
        <div className="project-row"><Folder size={15}/><input aria-label="Project name" value={project} onChange={e => setProject(e.target.value)} /></div>
        <div className="project-actions">
          <button disabled={busy} onClick={() => void createProject()}><FolderPlus size={14}/> New</button>
          <button disabled={busy} onClick={() => void refreshProjects()}><RefreshCw size={14}/> Refresh</button>
        </div>
        <select className="project-picker" aria-label="Open saved project" value="" onChange={e => void loadProject(e.target.value)}>
          <option value="">Open saved project…</option>
          {projects.map(item => <option key={item.name} value={item.name}>{item.name} ({item.file_count})</option>)}
        </select>
        {Object.entries(groups).map(([group, items]) => <div className="file-group" key={group}>
          <div className="group-label"><ChevronDown size={13}/><Folder size={13}/>{group.toUpperCase()}</div>
          {items.map(file => <button className={file.path === activePath ? "file-row selected" : "file-row"} key={file.path} onClick={() => selectFile(file)}><FileCode2 size={14}/>{file.name}</button>)}
        </div>)}
        {!files.length && <div className="empty-workspace"><Code2 size={24}/><p>Abhi project files nahi hain. Neeche prompt likh kar Build project dabayein.</p></div>}
        <div className="sidebar-foot"><Smartphone size={13}/> Mobile-first workspace</div>
      </aside>}
      <main className="main-area">
        <div className="project-toolbar">
          <div className="crumb"><button className="icon-btn mobile-only" onClick={() => setShowFiles(!showFiles)}><Menu size={17}/></button><span>Project</span><ChevronRight size={13}/><b>{project || "Untitled project"}</b><ChevronRight size={13}/><span>{active?.name || "No file selected"}</span></div>
          <div className="toolbar-actions">
            <button className="subtle-btn" disabled={busy || !files.length} onClick={saveDraft}>Save draft</button>
            <button className="subtle-btn" disabled={busy || !files.length} onClick={() => void saveProject()}>Save project</button>
            <button className="subtle-btn" disabled={!files.length} onClick={() => void navigator.clipboard.writeText(code).then(() => setAiReply("Current file code copied."), () => setAiReply("Clipboard unavailable; select and copy the editor text."))}>Copy code</button><button className="subtle-btn" disabled={!files.length} onClick={() => { const text=files.map(file => "--- "+file.path+" --- "+(file.path===activePath?code:file.content)).join(" | "); if(navigator.share) void navigator.share({title:project,text}).catch(()=>{}); else void navigator.clipboard.writeText(text).then(()=>setAiReply("Project source copied for sharing.")); }}>Share</button><button className="primary-btn" disabled={busy || !files.length} onClick={() => void exportProject()}><Download size={14}/> ZIP</button>
          </div>
        </div>
        <div className="editor-tabs"><div className="tab-active"><FileCode2 size={14}/>{active?.name || "Welcome"}</div><div className="tab-fill"/><button className="subtle-btn" onClick={() => setPreview(!preview)}><Globe2 size={13}/>{preview ? "Hide preview" : "Preview"}</button></div>
        <div className={preview ? "editor-preview split" : "editor-preview"}>
          <section className="editor-pane">
            {active ? <><div className="pane-label"><span><Code2 size={13}/>{active.path}</span><span>Editable source</span></div><Suspense fallback={<div className="editor-loading" role="status">Loading code editor…</div>}><CodeEditor value={code} language={active.language} onChange={setCode}/></Suspense></> :
              <div className="empty-workspace"><Crown size={32}/><h2>MY OWN VIP CODE STUDIO</h2><p>Apna idea neeche likhein. Build project button se multi-file project generate karne ki request bhejein.</p></div>}
          </section>
          {preview && <section className="preview-pane"><div className="pane-label"><span><Globe2 size={13}/>Live preview</span></div><iframe title="Project preview" sandbox="allow-scripts" srcDoc={previewDoc}/></section>}
        </div>
        <section className="bottom-panel">
          <div className="panel-title"><Bot size={15}/> {copy.workbench}<span className="muted">· AI coding assistant</span><span className="tab-fill"/><span className="local-pill">MODEL CONNECTION REQUIRED</span></div>
          <div className="assistant-panel">
            <div className="assistant-head"><div className="ai-icon"><Sparkles size={17}/></div><div><strong>Code likhwane ke liye apna prompt yahan dein</strong><small>Complete app, new feature, bug fix ya current file edit.</small></div></div>
            <div className="conversation-feed" aria-live="polite">{chatMessages.map((message,index)=><div className={"chat-message "+message.role} key={index}><strong>{message.role === "user" ? "You" : "Code Studio"}</strong><p>{message.text}</p></div>)}{!busy && <div className="chat-message assistant"><strong>Code Studio</strong><p>{aiReply}</p></div>}{busy && <div className="chat-message assistant"><strong>Code Studio</strong><p>{aiReply}</p></div>}</div>
            <div className="prompt-controls">
              <label htmlFor="target-select">Platform</label>
              <select id="target-select" value={target} onChange={e => setTarget(e.target.value as Target)}><option value="web">Website</option><option value="android">Android / Kotlin</option><option value="python">Python</option><option value="fullstack">Full-stack</option><option value="desktop">Desktop</option></select>
              <label htmlFor="mode-select">Mode</label>
              <select id="mode-select" value={mode} onChange={e => setMode(e.target.value as "create" | "modify")}><option value="create">New project</option><option value="modify">Modify project</option></select>
            </div>
            <div className="prompt-row">
              <textarea value={prompt} onChange={e => setPrompt(e.target.value)} placeholder="Misal: Roman Urdu mein samjho aur ek modern shopping website banao. Home, products, cart, login aur README ki files generate karo…" aria-label="AI coding prompt"/>
              <div className="prompt-buttons">
                <button className="primary-btn" disabled={busy} onClick={() => void generateProject()}><Sparkles size={14}/>{busy ? copy.working : copy.build}</button>
                <button className="subtle-btn" disabled={busy || !files.length} onClick={() => {setMode("modify"); void generateProject();}}>{copy.improve}</button>
                <button className="subtle-btn" disabled={busy || !files.length} onClick={() => void editCurrentFile()}>{copy.edit}</button>
              </div>
              <div className="prompt-buttons">
                <select aria-label="Assistant action" value={assistAction} onChange={e => setAssistAction(e.target.value as AssistAction)}><option value="analyze">Analyze project</option><option value="explain">Explain code</option><option value="debug">Debug</option><option value="dependencies">Check dependencies</option></select>
                <button className="subtle-btn" disabled={busy || !files.length} onClick={() => void askAssistant()}>{copy.askAI}</button>\n                <button className="subtle-btn" disabled={busy || !files.length} onClick={() => void validateProject()}>Check syntax</button>
              </div>
            </div>
            <details className="context-details"><summary>Engine connection settings</summary>
              <label htmlFor="engine-url">Backend API URL</label>
              <input id="engine-url" value={engineBase} onChange={e => setEngineBase(e.target.value)} placeholder="https://your-engine.example.com" />
              <div className="prompt-buttons"><button className="subtle-btn" onClick={() => {localStorage.setItem("studio-engine-url",engineBase.trim().replace(/\/$/,""));setAiReply("Backend URL saved in this browser. Test connection to check it.");}}>Save connection</button><button className="primary-btn" onClick={() => void checkEngine()}>Test connection</button></div>
              <p>GitHub Pages sirf website host karta hai. AI generation ke liye alag running backend/model server URL zaroori hai. Default 127.0.0.1 tabhi chalega jab engine isi device par run ho.</p>
            </details>
          </div>
        </section>
      </main>
    </div>
    <footer className="statusbar"><span>● VIP Coding Workspace</span><span><Activity size={12}/> {engine}</span><span className="status-spacer"/><span>{files.length} files · {mode === "create" ? "New project" : "Modify project"}</span></footer>
  </div>;
}
