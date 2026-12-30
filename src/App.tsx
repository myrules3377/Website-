import { lazy, Suspense, useEffect, useMemo, useRef, useState } from "react";
import { strToU8, zipSync } from "fflate";
import { Activity, ChevronDown, ChevronRight, Code2, Crown, Download, FileCode2, Folder, Globe2, Menu, Plus, Save, Smartphone, Sparkles, X } from "lucide-react";
import { inferUniversalTarget } from "./universalProjectGenerator";
import { getModelConnectionState, resolveCapabilities } from "./capabilityRegistry";
import { diagnoseProject } from "./projectDiagnostics";
import { analyzePrompt, formatPromptPlan } from "./promptPlanner";
import { generateOwnedModelProject, getLocalRuntimeStatus, installOwnedModelBundle, runOwnedModel, type LocalRuntimeStatus } from "./localEngineClient";
const CodeEditor = lazy(() => import("./CodeEditor"));

type FileItem = { name: string; path: string; language: string; content: string };
type WorkspaceTab = { id: string; name: string };
const STORAGE_KEY = "my-own-ai-code-studio-offline-v1";
const SAVED_KEY = STORAGE_KEY + ":saved-projects";
const starterFiles: FileItem[] = [
  { name: "index.html", path: "src/index.html", language: "html", content: '<main class="hero">\n  <h1>Welcome to VIP Code Studio</h1>\n  <p>Choose an offline template or edit this file.</p>\n</main>' },
  { name: "app.js", path: "src/app.js", language: "javascript", content: 'console.log("VIP Code Studio is ready.");' },
  { name: "style.css", path: "src/style.css", language: "css", content: 'body { margin: 0; font-family: system-ui, sans-serif; }' }
];
const languageFor = (path: string) => path.endsWith(".py") ? "python" : path.endsWith(".css") ? "css" : path.endsWith(".html") || path.endsWith(".htm") ? "html" : path.endsWith(".json") ? "json" : path.endsWith(".md") ? "markdown" : "javascript";
const safeRead = (key: string, fallback: any) => { try { const value = JSON.parse(localStorage.getItem(key) || "null"); return value ?? fallback; } catch { return fallback; } };
const safeWrite = (key: string, value: unknown) => { try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch { return false; } };

export default function App() {
  const [workspaceTabs, setWorkspaceTabs] = useState<WorkspaceTab[]>(() => safeRead(STORAGE_KEY + ":tabs", [{ id: "workspace-1", name: "My First Project" }]));
  const [activeWorkspaceId, setActiveWorkspaceId] = useState(() => localStorage.getItem(STORAGE_KEY + ":active") || "workspace-1");
  const initial = safeRead(STORAGE_KEY + ":workspace:" + (localStorage.getItem(STORAGE_KEY + ":active") || "workspace-1"), null) || safeRead(STORAGE_KEY + ":draft", { files: starterFiles, activePath: starterFiles[0].path, code: starterFiles[0].content, project: "My First Project", prompt: "", mode: "create", chatMessages: [] });
  const [files, setFiles] = useState<FileItem[]>(Array.isArray(initial.files) ? initial.files : starterFiles);
  const [activePath, setActivePath] = useState(initial.activePath || starterFiles[0].path);
  const [code, setCode] = useState(initial.code ?? starterFiles[0].content);
  const [project, setProject] = useState(initial.project || "My First Project");
  const [prompt, setPrompt] = useState(initial.prompt || "");
  const [mode, setMode] = useState<"create" | "modify">(initial.mode || "create");
  const [uiLanguage, setUiLanguage] = useState<"roman" | "en" | "ur">(() => (localStorage.getItem("studio-ui-language") as any) || "roman");
  const [showFiles, setShowFiles] = useState(() => !window.matchMedia("(max-width: 600px)").matches);
  const [preview, setPreview] = useState(false);
  const [busy, setBusy] = useState(false);
  const [engineUrl, setEngineUrl] = useState(() => localStorage.getItem("vip-local-engine-url") || "http://127.0.0.1:8000");
  const [engineStatus, setEngineStatus] = useState<LocalRuntimeStatus | null>(null);
  const [selectedModelFiles, setSelectedModelFiles] = useState<File[]>([]);
  const modelFileInputRef = useRef<HTMLInputElement>(null);
  const [reasoningMode, setReasoningMode] = useState<"fast" | "deep">("deep");
  const [aiReply, setAiReply] = useState("Offline workspace tayyar hai. Prompt se web ya Android project scaffold banayein, ya files manually edit karein.");
  const [chatMessages, setChatMessages] = useState<{role:"user"|"assistant";text:string}[]>(initial.chatMessages || []);
  const [savedProjects, setSavedProjects] = useState<Record<string, FileItem[]>>(() => safeRead(SAVED_KEY, {}));
  const copy = {
    roman: { explorer:"PROJECT EXPLORER", save:"Save draft", export:"ZIP", workbench:"OFFLINE WORKBENCH", build:"Build offline project", working:"Kaam ho raha hai…", language:"Zaban" },
    en: { explorer:"PROJECT EXPLORER", save:"Save draft", export:"ZIP", workbench:"OFFLINE WORKBENCH", build:"Build offline project", working:"Working…", language:"Language" },
    ur: { explorer:"پروجیکٹ ایکسپلورر", save:"ڈرافٹ محفوظ کریں", export:"ZIP", workbench:"آف لائن ورک بینچ", build:"آف لائن پروجیکٹ بنائیں", working:"کام جاری ہے…", language:"زبان" }
  }[uiLanguage];
  const active = files.find(file => file.path === activePath) || files[0];
  const modelConnection = getModelConnectionState(null);
  const capabilityList = resolveCapabilities(null);
  const capabilitySummary = capabilityList.filter(item => item.level !== "unavailable").length;
  const groups = useMemo(() => files.reduce<Record<string, FileItem[]>>((acc, file) => { const group = file.path.includes("/") ? file.path.split("/")[0] : "root"; (acc[group] ??= []).push(file); return acc; }, {}), [files]);

  useEffect(() => {
    const snapshot = { files, activePath, code, project, prompt, mode, chatMessages };
    const ok = safeWrite(STORAGE_KEY + ":workspace:" + activeWorkspaceId, snapshot);
    safeWrite(STORAGE_KEY + ":draft", snapshot);
    safeWrite(STORAGE_KEY + ":tabs", workspaceTabs);
    try { localStorage.setItem(STORAGE_KEY + ":active", activeWorkspaceId); } catch {}
    if (!ok) setAiReply("Browser storage full hai. ZIP export karke backup bana lein.");
  }, [files, activePath, code, project, prompt, mode, chatMessages, activeWorkspaceId, workspaceTabs]);

  useEffect(() => {
    setWorkspaceTabs(old => old.map(tab => tab.id === activeWorkspaceId && tab.name !== (project || "Untitled project") ? { ...tab, name: project || "Untitled project" } : tab));
  }, [project, activeWorkspaceId]);

  function snapshotCurrent() {
    safeWrite(STORAGE_KEY + ":workspace:" + activeWorkspaceId, { files, activePath, code, project, prompt, mode, chatMessages });
  }
  function newWorkspace() {
    snapshotCurrent();
    const id = "workspace-" + Date.now().toString(36);
    setWorkspaceTabs(old => [...old, { id, name: "New Project" }]);
    setActiveWorkspaceId(id); setProject("New Project"); setFiles([]); setActivePath(""); setCode(""); setPrompt(""); setMode("create"); setChatMessages([]);
    setAiReply("Naya workspace ready hai. Neeche apna prompt likhein ya pehli file banayein."); setPreview(false); setShowFiles(false);
  }
  function switchWorkspace(id: string) {
    if (id === activeWorkspaceId) return;
    snapshotCurrent();
    const saved = safeRead(STORAGE_KEY + ":workspace:" + id, null);
    setActiveWorkspaceId(id);
    setFiles(saved?.files || []); setActivePath(saved?.activePath || ""); setCode(saved?.code || ""); setProject(saved?.project || "New Project");
    setPrompt(saved?.prompt || ""); setMode(saved?.mode || "create"); setChatMessages(saved?.chatMessages || []);
    setAiReply("Workspace is device se restore ho gaya."); setPreview(false);
  }
  function closeWorkspace(id: string) {
    if (workspaceTabs.length <= 1) { setAiReply("Kam az kam ek workspace tab khula rehna chahiye."); return; }
    const remaining = workspaceTabs.filter(tab => tab.id !== id);
    if (id === activeWorkspaceId) switchWorkspace(remaining[0].id);
    try { localStorage.removeItem(STORAGE_KEY + ":workspace:" + id); } catch {}
    setWorkspaceTabs(remaining);
  }
  function createProject() {
    const name = project.trim() || "New Project";
    setProject(name); setFiles([]); setActivePath(""); setCode(""); setMode("create");
    setPrompt(""); setChatMessages([]); setPreview(false); setShowFiles(false); setAiReply("Local project workspace create ho gaya. Prompt likhein ya Add file se pehli file banayein.");
  }
  function saveProject() {
    if (!files.length) { setAiReply("Save karne se pehle project build karein ya files add karein."); return; }
    const updated = { ...savedProjects, [project || "My First Project"]: files.map(file => file.path === activePath ? { ...file, content: code } : file) };
    setSavedProjects(updated);
    if (safeWrite(SAVED_KEY, updated)) setAiReply("Project isi device ke browser storage mein save ho gaya. Internet ya backend ki zaroorat nahi.");
    else setAiReply("Browser storage full hai. ZIP export use karein.");
  }
  function loadProject(name: string) {
    const loaded = savedProjects[name];
    if (!loaded) return;
    setProject(name); setFiles(loaded); setActivePath(loaded[0]?.path || ""); setCode(loaded[0]?.content || ""); setMode("modify");
    setAiReply("Saved project device se load ho gaya.");
  }
  function saveDraft() {
    setFiles(old => old.map(file => file.path === activePath ? { ...file, content: code } : file));
    setAiReply("Draft automatically is device par save ho raha hai.");
  }
  function addFile() {
    const raw = window.prompt("New file path (example: src/new.js)");
    if (!raw?.trim()) return;
    const path = raw.trim().replace(/^\/+/, "");
    if (files.some(file => file.path === path) || path.split("/").some(part => !part || part === "." || part === "..")) { setAiReply("File path invalid hai ya pehle se mojood hai."); return; }
    const file = { name: path.split("/").pop()!, path, language: languageFor(path), content: "" };
    setFiles(old => [...old, file]); setActivePath(path); setCode("");
  }
  function selectFile(file: FileItem) { setActivePath(file.path); setCode(file.content); if (window.matchMedia("(max-width: 600px)").matches) setShowFiles(false); }
  async function connectLocalEngine() {
    try {
      localStorage.setItem("vip-local-engine-url", engineUrl.trim());
      const status = await getLocalRuntimeStatus(engineUrl);
      setEngineStatus(status);
      setAiReply(status.owned_model.ready
        ? "Local engine connected. Owned-model checkpoint hash verified. Quality still requires held-out coding benchmarks."
        : "Local engine connected, lekin original model checkpoint abhi installed/verified nahi. Template engine available ho sakta hai; AI model abhi disconnected hai.");
    } catch (error) {
      setEngineStatus(null);
      setAiReply(error instanceof Error ? error.message : "Local engine connect nahi hua. Engine ko isi device par start karein.");
    }
  }
  async function installSelectedModel() {
    if (!selectedModelFiles.length) { setAiReply("Pehle model files select karein."); return; }
    setBusy(true);
    try {
      const packageFiles: Record<string, Uint8Array> = {};
      for (const file of selectedModelFiles) {
        const relative = (file as File & { webkitRelativePath?: string }).webkitRelativePath;
        const safeName = (relative || file.name).replace(/\\\\/g, "/").split("/").filter(part => part && part !== "." && part !== "..").join("/");
        if (!safeName || safeName.startsWith("/")) throw new Error("Model file path invalid hai.");
        packageFiles[safeName] = new Uint8Array(await file.arrayBuffer());
      }
      const bundleBytes = zipSync(packageFiles, { level: 0 });
      const bundle = new File([bundleBytes], "selected-model-files.zip", { type: "application/zip" });
      const installed = await installOwnedModelBundle(engineUrl, bundle);
      const status = await getLocalRuntimeStatus(engineUrl);
      setEngineStatus(status);
      setAiReply(installed.model_name + " install aur verify ho gaya. " + installed.message +
        (status.generation_ready ? " Ab prompts isi local owned model ko bheje jayenge." : " Model ready nahi; prompts abhi run nahi honge."));
    } catch (error) {
      setAiReply(error instanceof Error ? error.message : "Model install nahi ho saka. Local engine start karke dobara koshish karein.");
    } finally { setBusy(false); }
  }
  async function runOriginalModel() {
    if (prompt.trim().length < 3) { setAiReply("Pehle model ke liye prompt likhein."); return; }
    setBusy(true);
    try {
      const result = await runOwnedModel(engineUrl, prompt.trim(), reasoningMode);
      setAiReply(result.model_name + " · " + result.architecture + " · " + (result.reasoning_mode || reasoningMode) + " reasoning" +
        (result.tool_verified ? " · VERIFIED LOCAL TOOL: " + (result.tool_category || "structured reasoning") :
          " · " + (result.reasoning_passes || 1) + " model pass(es)") +
        (result.review_fallback_used ? " · NO RELIABLE MODEL ANSWER" : "") +
        "\n\n" + result.output + "\n\n" + (result.warning || ""));
      setChatMessages(old => [...old, { role: "user", text: prompt.trim() }, { role: "assistant", text: result.output }]);
    } catch (error) {
      setAiReply(error instanceof Error ? error.message : "Original model inference unavailable.");
    } finally { setBusy(false); }
  }
  function analyzeCurrentPrompt() {
    if (prompt.trim().length < 8) { setAiReply("Prompt kam az kam 8 characters ka likhein."); return; }
    const plan = analyzePrompt(prompt, project);
    setAiReply(formatPromptPlan(plan));
  }
  async function generateProjectWithOriginalModel() {
    if (!engineStatus?.owned_model.ready) { setAiReply("Original model checkpoint ready nahi. Pehle verified model install karein."); return; }
    if (prompt.trim().length < 8) { setAiReply("Project idea kam az kam 8 characters ka hona chahiye."); return; }
    setBusy(true);
    try {
      const plan = analyzePrompt(prompt, project);
      const inferred = inferUniversalTarget(prompt);
      const target = inferred === "android-kotlin" ? "android"
        : inferred === "ios-swift" ? "ios"
        : inferred === "desktop-electron" ? "desktop"
        : inferred === "game-canvas" ? "games"
        : inferred === "backend-node" ? "backend"
        : inferred === "database-sql" ? "database"
        : inferred;
      const result = await generateOwnedModelProject(engineUrl, {
        prompt: prompt.trim() + "\n\n" + formatPromptPlan(plan), project_name: project || "Generated Project", target,
        mode: mode === "modify" ? "modify" : "create",
        existing_files: mode === "modify" ? files.map(file => file.path === activePath ? { path: file.path, content: code } : { path: file.path, content: file.content }) : [],
      });
      const generated = result.files.map(item => ({ path: item.path, name: item.path.split("/").pop() || item.path, language: languageFor(item.path), content: item.content }));
      setProject(result.project_name);
      setFiles(generated); setActivePath(generated[0].path); setCode(generated[0].content);
      setMode("modify"); setChatMessages(old => [...old, { role: "user", text: prompt.trim() }, { role: "assistant", text: result.summary }]);
      setPrompt("");
      setAiReply(result.model_name + " proposal received: " + result.file_count + " files. " + result.warning);
    } catch (error) {
      setAiReply(error instanceof Error ? error.message : "Original model project generation failed.");
    } finally { setBusy(false); }
  }
  async function generateProject() {
    // Never silently substitute a fixed template for the user's requested AI project.
    await generateProjectWithOriginalModel();
  }
  function analyzeProject() {
    if (!files.length) { setAiReply("Pehle project build ya open karein."); return; }
    const current = files.map(file => file.path === activePath ? { ...file, content: code } : file);
    const diagnostics = diagnoseProject(current);
    const errors = diagnostics.filter(item => item.severity === "error").length;
    const warnings = diagnostics.filter(item => item.severity === "warning").length;
    setAiReply("Offline static analysis: " + current.length + " files checked; " + errors + " errors, " + warnings + " warnings. " + (diagnostics.length ? diagnostics.slice(0, 8).map(item => item.file + ": " + item.message).join(" | ") : "No supported static issues found.") + " Note: this is not AI code review or compiler execution.");
  }
  function validateProject() {
    if (!files.length) { setAiReply("Pehle project build karein."); return; }
    const current = files.map(file => file.path === activePath ? { ...file, content: code } : file);
    const diagnostics = diagnoseProject(current);
    const errors = diagnostics.filter(item => item.severity === "error");
    const warnings = diagnostics.filter(item => item.severity === "warning");
    setAiReply(diagnostics.length ? "Offline validation: " + errors.length + " errors, " + warnings.length + " warnings. " + diagnostics.slice(0, 10).map(item => item.file + ": " + item.message).join(" | ") : "Offline static validation passed: no supported issues found. This is not a full compiler, runtime or security test.");
  }
  function exportProject() {
    if (!files.length) { setAiReply("Export karne ke liye pehle project banayein."); return; }
    const current = files.map(file => file.path === activePath ? { ...file, content: code } : file);
    const archive = zipSync(Object.fromEntries(current.map(file => [file.path, strToU8(file.content)])));
    const blob = new Blob([archive], { type: "application/zip" });
    const url = URL.createObjectURL(blob); const link = document.createElement("a");
    link.href = url; link.download = (project.replace(/[^A-Za-z0-9._-]/g, "-") || "project") + ".zip";
    document.body.appendChild(link); link.click(); link.remove(); window.setTimeout(() => URL.revokeObjectURL(url), 1500);
    setAiReply("ZIP file is device par download ho gayi. " + current.length + " files included.");
  }
  const previewFiles = files.map(file => file.path === activePath ? { ...file, content: code } : file);
  const htmlFile = previewFiles.find(file => file.path === activePath && /\.html?$/i.test(file.path)) || previewFiles.find(file => /(^|\/)index\.html?$/i.test(file.path)) || previewFiles.find(file => /\.html?$/i.test(file.path));
  const cssFile = previewFiles.find(file => /\.css$/i.test(file.path));
  const jsFile = previewFiles.find(file => /\.js$/i.test(file.path));
  let previewDoc = htmlFile?.content || '<main style="font-family:system-ui;padding:24px;color:#111"><h2>Live preview</h2><p>Add an HTML file to preview.</p></main>';
  if (htmlFile) {
    previewDoc = previewDoc.replace(/<link\b[^>]*href=["'][^"']+\.css(?:\?[^"']*)?["'][^>]*>/gi, "").replace(/<script\b[^>]*src=["'][^"']+\.js(?:\?[^"']*)?["']>\s*<\/script>/gi, "");
    const styleTag = cssFile ? "<style>" + cssFile.content.replace(/<\/style/gi, "<\\/style") + "</style>" : "";
    const scriptTag = jsFile ? "<script>" + jsFile.content.replace(/<\/script/gi, "<\\/script") + "</script>" : "";
    previewDoc = previewDoc.includes("</head>") ? previewDoc.replace("</head>", styleTag + "</head>") : styleTag + previewDoc;
    previewDoc = previewDoc.includes("</body>") ? previewDoc.replace("</body>", scriptTag + "</body>") : previewDoc + scriptTag;
  }

  return <div className="app-shell">
    <header className="topbar">
      <div className="brand-mark vip-mark"><Crown size={20}/><span>VIP</span></div>
      <div className="brand-copy"><strong>MY OWN <i className="vip-word">VIP</i><span> / AI CODE STUDIO</span></strong><small>YOUR PRIVATE OFFLINE DEVELOPMENT WORKSPACE</small></div>
      <div className="top-spacer"/>
      <div className="engine-status"><i className="status-dot"/><span>Offline workspace · Original model not connected</span></div>
      <div className="language-control"><span>{copy.language}</span><select value={uiLanguage} onChange={event => { setUiLanguage(event.target.value as any); localStorage.setItem("studio-ui-language", event.target.value); }} aria-label="Interface language"><option value="roman">Roman Urdu</option><option value="en">English</option><option value="ur">اردو</option></select></div>
      <button className="new-workspace-top" onClick={newWorkspace} title="New workspace"><Plus size={15}/> New tab</button>
    </header>
    <nav className="workspace-tabs" aria-label="Project workspaces">
      {workspaceTabs.map(tab => <div className={tab.id === activeWorkspaceId ? "workspace-tab active" : "workspace-tab"} key={tab.id}>
        <button className="workspace-tab-select" onClick={() => switchWorkspace(tab.id)} title={tab.name}><Code2 size={13}/><span>{tab.name}</span></button>
        {workspaceTabs.length > 1 && <button className="workspace-tab-close" onClick={() => closeWorkspace(tab.id)} aria-label={"Close " + tab.name}>×</button>}
      </div>)}
      <button className="workspace-tab-add" onClick={newWorkspace} aria-label="New project tab"><Plus size={15}/></button>
    </nav>
    <div className="workspace">
      {showFiles && <><button className="sidebar-backdrop" aria-label="Close file explorer" onClick={() => setShowFiles(false)}/><aside className="file-sidebar">
        <div className="side-heading"><span>{copy.explorer}</span><div className="side-heading-actions"><button onClick={addFile} title="Add file" aria-label="Add file"><Plus size={15}/></button><button className="sidebar-close" onClick={() => setShowFiles(false)} title="Close file explorer" aria-label="Close file explorer"><X size={15}/></button></div></div>
        <div className="project-row"><Folder size={15}/><input aria-label="Project name" value={project} onChange={event => setProject(event.target.value)}/></div>
        <div className="project-actions"><button onClick={createProject}><Plus size={13}/> New</button><button onClick={saveProject}><Save size={13}/> Save local</button></div>
        <select className="project-picker" aria-label="Open saved project" value="" onChange={event => loadProject(event.target.value)}><option value="">Open saved project…</option>{Object.keys(savedProjects).map(name => <option key={name} value={name}>{name} ({savedProjects[name].length})</option>)}</select>
        {Object.entries(groups).map(([group, items]) => <div className="file-group" key={group}><div className="group-label"><ChevronDown size={13}/><Folder size={13}/>{group.toUpperCase()}</div>{items.map(file => <button className={file.path === activePath ? "file-row selected" : "file-row"} key={file.path} onClick={() => selectFile(file)}><FileCode2 size={14}/>{file.name}</button>)}</div>)}
        {!files.length && <div className="empty-workspace"><Code2 size={24}/><p>Prompt likhein aur universal offline scaffold engine se project build karein.</p></div>}
        <div className="sidebar-foot"><Smartphone size={13}/> Local device storage · No backend</div>
      </aside></>}
      <main className="main-area">
        <div className="project-toolbar"><div className="crumb"><button className="icon-btn mobile-only" onClick={() => setShowFiles(!showFiles)}><Menu size={17}/></button><span>Project</span><ChevronRight size={13}/><b>{project || "Untitled project"}</b><ChevronRight size={13}/><span>{active?.name || "No file selected"}</span></div>
          <div className="toolbar-actions"><button className="subtle-btn" disabled={!files.length} onClick={saveDraft}>Save draft</button><button className="subtle-btn" disabled={!files.length} onClick={saveProject}>Save project</button><button className="subtle-btn" disabled={!active} onClick={() => void navigator.clipboard?.writeText(code).then(() => setAiReply("Code copied."), () => setAiReply("Clipboard permission unavailable."))}>Copy code</button><button className="primary-btn" disabled={!files.length} onClick={exportProject}><Download size={14}/> ZIP</button></div>
        </div>
        <div className="editor-tabs"><div className="tab-active"><FileCode2 size={14}/>{active?.name || "Welcome"}</div><div className="tab-fill"/><button className="subtle-btn" onClick={() => setPreview(!preview)}><Globe2 size={13}/>{preview ? "Hide preview" : "Preview"}</button></div>
        <div className={preview ? "editor-preview split" : "editor-preview"}><section className="editor-pane">{active ? <><div className="pane-label"><span><Code2 size={13}/>{active.path}</span><span>Editable source · Auto-saved locally</span></div><Suspense fallback={<div className="editor-loading">Loading editor…</div>}><CodeEditor value={code} language={active.language} onChange={setCode}/></Suspense></> : <div className="empty-workspace new-project-empty"><Crown size={32}/><h2>Start your new project</h2><p>Yeh workspace abhi blank hai. Apna idea neeche likhein ya File Explorer se pehli file banayein.</p><textarea value={prompt} onChange={event => setPrompt(event.target.value)} placeholder="Misal: Create a complete website with Calculator, To-Do and Notes Manager…" aria-label="New project prompt"/><button className="primary-btn" onClick={generateProject} disabled={busy || prompt.trim().length < 8}><Sparkles size={14}/>{busy ? copy.working : copy.build}</button><button className="subtle-btn first-file-button" onClick={addFile}><Plus size={14}/> Create first file</button></div>}</section>
          {preview && <section className="preview-pane"><div className="pane-label"><span><Globe2 size={13}/>Live preview</span></div><iframe title="Project preview" sandbox="allow-scripts" srcDoc={previewDoc}/></section>}
        </div>
        <section className="bottom-panel"><div className="panel-title"><Code2 size={15}/> {copy.workbench}<span className="muted">· {capabilitySummary} starter capabilities · model: {modelConnection}</span><span className="tab-fill"/><span className="local-pill">NO INTERNET / NO BACKEND</span></div>
          <div className="assistant-panel"><div className="assistant-head"><div className="ai-icon"><Sparkles size={17}/></div><div><strong>Apna project idea yahan likhein</strong><small>Web, Android, Flutter, iOS, Desktop, 2D Games, Backend aur SQLite starter files local generate hote hain. Ye AI model generation nahi; aapki files isi device par rehti hain.</small></div></div>
            <div className="conversation-feed" aria-live="polite">{chatMessages.map((message,index)=><div className={"chat-message "+message.role} key={index}><strong>{message.role === "user" ? "You" : "Code Studio"}</strong><p>{message.text}</p></div>)}<div className="chat-message assistant"><strong>Code Studio</strong><p>{aiReply}</p></div></div>
            <div className="model-file-picker" style={{display:"flex",flexWrap:"wrap",alignItems:"center",gap:10,padding:"12px 14px",marginBottom:12,border:"1px solid rgba(255,215,0,.28)",borderRadius:12,background:"rgba(255,215,0,.045)"}}>
              <input ref={modelFileInputRef} type="file" multiple accept=".zip,.pt,.pth,.bin,.safetensors,.gguf,.onnx,.tflite,.model,.json,.txt,.yaml,.yml,.tokenizer" hidden onChange={event => {
                const files = Array.from(event.target.files || []);
                if (!files.length) return;
                if (files.length > 30) { setSelectedModelFiles([]); setAiReply("Ek import mein maximum 30 files select kar sakte hain."); event.target.value = ""; return; }
                const totalBytes = files.reduce((sum, file) => sum + file.size, 0);
                if (totalBytes > 512 * 1024 * 1024) { setSelectedModelFiles([]); setAiReply("Selected files ka total size 512 MB se zyada hai."); event.target.value = ""; return; }
                setSelectedModelFiles(files);
                setAiReply(files.length + " files select hui hain. ZIP files automatically extract hongi; compatible model manifest aur architecture verify honge.");
              }} />
              <button type="button" className="primary-btn" onClick={() => modelFileInputRef.current?.click()}><Download size={14}/> Select Model Files (Max 30)</button>
              <span className="muted" style={{minWidth:0,overflowWrap:"anywhere"}}>{selectedModelFiles.length ? selectedModelFiles.length + " files · " + (selectedModelFiles.reduce((sum, file) => sum + file.size, 0) / (1024 * 1024)).toFixed(2) + " MB · " + selectedModelFiles.slice(0, 3).map(file => file.name).join(", ") + (selectedModelFiles.length > 3 ? " …" : "") : "ZIP, PyTorch, Safetensors, GGUF, ONNX aur tokenizer/config files select karein"}</span>
              {selectedModelFiles.length > 0 && <button type="button" className="primary-btn" disabled={busy || !engineUrl.trim()} onClick={() => void installSelectedModel()}>Extract, Install & Verify</button>}
              {selectedModelFiles.length > 0 && <button type="button" className="subtle-btn" onClick={() => { setSelectedModelFiles([]); if (modelFileInputRef.current) modelFileInputRef.current.value = ""; }}>Clear</button>}
              <small style={{flexBasis:"100%",color:"var(--muted,#9ca3af)"}}>Maximum 30 files. ZIPs aur nested ZIPs extract honge. Format names select kiye ja sakte hain, lekin actual inference tabhi hoga jab is runtime ka architecture, tokenizer aur checkpoint compatible hon. Is waqt verified loader native PyTorch owned-checkpoint format support karta hai; GGUF/Safetensors/ONNX/TFLite abhi import-detect only hain, inference-ready nahi.</small>
            </div>
            <div className="prompt-controls"><label htmlFor="engine-url">Local engine</label><input id="engine-url" value={engineUrl} onChange={event => setEngineUrl(event.target.value)} aria-label="Local engine URL" placeholder="http://127.0.0.1:8000"/><button className="subtle-btn" onClick={() => void connectLocalEngine()}>Connect</button><span className="muted">{engineStatus?.owned_model.ready ? "Owned model checkpoint verified" : engineStatus ? "Engine connected · supported Deep tools ready; general model checkpoint not installed" : "Engine not connected"}</span><label htmlFor="target-select">Platform</label><select id="target-select" value="auto" disabled><option value="auto">Auto detect · Web / Android / Flutter / iOS / Desktop / Games / Backend / SQLite</option></select><label htmlFor="reasoning-mode-select">Reasoning</label><select id="reasoning-mode-select" value={reasoningMode} onChange={event => setReasoningMode(event.target.value as "fast" | "deep")}><option value="deep">Deep · supported solvers + 2-pass review</option><option value="fast">Fast · greedy</option></select><label htmlFor="mode-select">Mode</label><select id="mode-select" value={mode} onChange={event => setMode(event.target.value as any)}><option value="create">New project</option><option value="modify">Manual edit</option></select></div>
            <div className="prompt-row"><textarea value={prompt} onChange={event => setPrompt(event.target.value)} placeholder="Misal: Create a complete Premium Notes Manager Website with search, categories, pinning and localStorage…" aria-label="Offline project prompt"/><div className="prompt-buttons"><button className="primary-btn" disabled={busy} onClick={generateProject}><Sparkles size={14}/>{busy ? copy.working : copy.build}</button><button className="subtle-btn" disabled={busy || !engineStatus?.engine_ready || (reasoningMode === "fast" && !engineStatus?.owned_model.ready) || prompt.trim().length < 3} onClick={() => void runOriginalModel()}>{reasoningMode === "deep" ? "Run Deep · 2-pass review" : "Run Fast model"}</button><button className="subtle-btn" disabled={busy || !engineStatus?.owned_model.ready || prompt.trim().length < 8} onClick={() => void generateProjectWithOriginalModel()}>Generate with original model</button><button className="subtle-btn" disabled={busy || prompt.trim().length < 8} onClick={analyzeCurrentPrompt}>Analyze prompt</button><button className="subtle-btn" disabled={!files.length} onClick={analyzeProject}>Analyze project</button><button className="subtle-btn" disabled={!files.length} onClick={validateProject}>Check files</button></div></div>
            <details className="context-details"><summary>Offline mode & capability status</summary><p>Backend API connection settings aur online model requests remove kar diye gaye hain. Generate Project ab sirf verified local original-model endpoint use karta hai; fixed templates ko AI output ke roop mein silently use nahi karta. Model checkpoint na ho to generation disabled rahegi. Full general-purpose AI model is build mein connected nahi hai. Pehli website visit par browser ko app files download karni hongi; service worker cache hone ke baad Studio offline open ho sakta hai.</p><ul>{capabilityList.map(item => <li key={item.id}><strong>{item.label}:</strong> {item.level} — {item.evidence}</li>)}</ul></details>
          </div>
        </section>
      </main>
    </div>
    <footer className="statusbar"><span>● VIP Offline Coding Workspace</span><span><Activity size={12}/> Local storage active</span><span className="status-spacer"/><span>{files.length} files · {mode === "create" ? "New project" : "Manual edit"}</span></footer>
  </div>;
}
