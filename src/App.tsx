import { lazy, Suspense, useEffect, useMemo, useState } from "react";
import { strToU8, zipSync } from "fflate";
import { generateWithBrowserModel, loadBrowserModel, type BrowserModel } from "./browserModelRuntime";
import { generateBrowserWebsite } from "./browserGenerator";
import { isSafeProjectPath, validateProjectFiles } from "./ownModelWorkflow";
import { generateProjectInChunks } from "./projectGeneration";
import { Activity, ChevronDown, ChevronRight, Code2, Crown, Download, FileCode2, Folder, Github, Globe2, Menu, Plus, Save, Smartphone, Sparkles, X } from "lucide-react";
import { resolveCapabilities } from "./capabilityRegistry";
import { diagnoseProject } from "./projectDiagnostics";
import { analyzePrompt, formatPromptPlan } from "./promptPlanner";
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
  const [aiReply, setAiReply] = useState("Offline workspace tayyar hai. Prompt se web ya Android project scaffold banayein, ya files manually edit karein.");
  const [browserModel, setBrowserModel] = useState<BrowserModel | null>(null);
  const [modelBusy, setModelBusy] = useState(false);
  const [modelStatus, setModelStatus] = useState("Loading your built-in model…");
  const [modelTokens, setModelTokens] = useState(256);
  const [generationMode, setGenerationMode] = useState<"multi-file" | "long-code">("multi-file");
  const [chatMessages, setChatMessages] = useState<{role:"user"|"assistant";text:string}[]>(initial.chatMessages || []);
  const [savedProjects, setSavedProjects] = useState<Record<string, FileItem[]>>(() => safeRead(SAVED_KEY, {}));
  const copy = {
    roman: { explorer:"PROJECT EXPLORER", save:"Save draft", export:"ZIP", workbench:"OFFLINE WORKBENCH", build:"Build offline project", working:"Kaam ho raha hai…", language:"Zaban" },
    en: { explorer:"PROJECT EXPLORER", save:"Save draft", export:"ZIP", workbench:"OFFLINE WORKBENCH", build:"Build offline project", working:"Working…", language:"Language" },
    ur: { explorer:"پروجیکٹ ایکسپلورر", save:"ڈرافٹ محفوظ کریں", export:"ZIP", workbench:"آف لائن ورک بینچ", build:"آف لائن پروجیکٹ بنائیں", working:"کام جاری ہے…", language:"زبان" }
  }[uiLanguage];
  const active = files.find(file => file.path === activePath) || files[0];
  const capabilityList = resolveCapabilities(null);
  const groups = useMemo(() => files.reduce<Record<string, FileItem[]>>((acc, file) => { const group = file.path.includes("/") ? file.path.split("/")[0] : "root"; (acc[group] ??= []).push(file); return acc; }, {}), [files]);

  useEffect(() => {
    let cancelled = false;
    const loadBundledModel = async () => {
      try {
        const cacheName = "own-model-bundle-v1";
        const cache = "caches" in window ? await caches.open(cacheName) : null;
        const modelUrl = new URL("models/own-model.zip", window.location.href).toString();
        let response: Response | undefined;
        try {
          const latest = await fetch(modelUrl, { cache: "no-store" });
          if (latest.status === 404) throw new Error("Built-in model package was not found in this website build.");
          if (!latest.ok) throw new Error("Latest built-in model package request failed with HTTP " + latest.status + ".");
          response = latest;
          if (cache) await cache.put(modelUrl, latest.clone());
        } catch (error) {
          if (error instanceof Error && error.message.includes("was not found")) throw error;
          response = cache ? await cache.match(modelUrl) : undefined;
          if (!response) throw error;
        }
        const blob = await response.blob();
        const modelFile = Object.assign(blob, { name: "built-in-own-model.zip" });
        const loaded = await loadBrowserModel(modelFile);
        if (cancelled) return;
        setBrowserModel(loaded);
        setModelStatus("Built-in model loaded · SHA-256 verified · quality not certified");
        setAiReply("Aapka built-in own model load ho gaya. ZIP upload ki zaroorat nahi. Prompt dein; output isi device ke browser mein generate hoga.");
      } catch (error) {
        if (cancelled) return;
        setBrowserModel(null);
        setModelStatus(error instanceof Error ? error.message : "Built-in model load nahi ho saka.");
        setAiReply("Built-in model load nahi hua. Website build mein model package ki availability verify karni hogi.");
      }
    };
    void loadBundledModel();
    return () => { cancelled = true; };
  }, []);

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
    if (modelBusy) { setAiReply("Model generation complete hone dein; workspace switch abhi locked hai."); return; }
    snapshotCurrent();
    const id = "workspace-" + Date.now().toString(36);
    setWorkspaceTabs(old => [...old, { id, name: "New Project" }]);
    setActiveWorkspaceId(id); setProject("New Project"); setFiles([]); setActivePath(""); setCode(""); setPrompt(""); setMode("create"); setChatMessages([]);
    setAiReply("Naya workspace ready hai. Neeche apna prompt likhein ya pehli file banayein."); setPreview(false); setShowFiles(false);
  }
  function switchWorkspace(id: string) {
    if (modelBusy) { setAiReply("Model generation complete hone dein; workspace switch abhi locked hai."); return; }
    if (id === activeWorkspaceId) return;
    snapshotCurrent();
    const saved = safeRead(STORAGE_KEY + ":workspace:" + id, null);
    setActiveWorkspaceId(id);
    setFiles(saved?.files || []); setActivePath(saved?.activePath || ""); setCode(saved?.code || ""); setProject(saved?.project || "New Project");
    setPrompt(saved?.prompt || ""); setMode(saved?.mode || "create"); setChatMessages(saved?.chatMessages || []);
    setAiReply("Workspace is device se restore ho gaya."); setPreview(false);
  }
  function closeWorkspace(id: string) {
    if (modelBusy) { setAiReply("Model generation complete hone dein; workspace close abhi locked hai."); return; }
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
    if (!isSafeProjectPath(path) || files.some(file => file.path === path)) { setAiReply("File path invalid hai ya pehle se mojood hai."); return; }
    const file = { name: path.split("/").pop()!, path, language: languageFor(path), content: "" };
    setFiles(old => [...old, file]); setActivePath(path); setCode("");
  }
  function selectFile(file: FileItem) { setActivePath(file.path); setCode(file.content); if (window.matchMedia("(max-width: 600px)").matches) setShowFiles(false); }
  async function generateWithOwnModel() {
    if (!browserModel) { setAiReply("Built-in model abhi load nahi hua; status check karein."); return; }
    if (prompt.trim().length < 1) { setAiReply("Model prompt likhein."); return; }
    const generationWorkspaceId = activeWorkspaceId;
    const generationPrompt = prompt.trim();
    setModelBusy(true);
    setAiReply("Phase 6 structured generation start ho rahi hai…");
    try {
      const currentFiles = files.map(file => file.path === activePath ? { ...file, content: code } : file);
      const initialFiles = mode === "modify" ? currentFiles.map(file => ({ path: file.path, content: file.content })) : [];
      const result = await generateProjectInChunks(
        generationPrompt,
        async (chunkPrompt, maxTokens) => {
          const generated = await generateWithBrowserModel(browserModel, chunkPrompt, maxTokens);
          if (!generated.text.trim()) throw new Error("Model returned an empty chunk; generation stopped safely.");
          return generated.text;
        },
        {
          mode: generationMode,
          initialFiles,
          maxNewTokens: modelTokens,
          validateProject: generated => {
            const diagnostics = diagnoseProject(generated);
            const enoughFiles = generationMode !== "multi-file" || generated.length >= 2;
            return {
              passed: enoughFiles && diagnostics.length === 0,
              feedback: [
                enoughFiles ? "" : "Project must contain at least two related files.",
                ...diagnostics.map(item => item.file + ": " + item.message),
              ].filter(Boolean).join("\n") || "No supported structural issues found.",
            };
          },
          onProgress: progress => setAiReply(
            "Phase 6 generation · calls " + progress.calls +
            " · files " + progress.files +
            " · substantive lines " + progress.substantiveLines +
            (progress.done ? " · target reached" : " · continuing…")
          ),
        },
      );
      if (activeWorkspaceId !== generationWorkspaceId) {
        throw new Error("Workspace changed during generation; stale model output was discarded.");
      }
      const generatedFiles = result.files.map(file => ({
        name: file.path.split("/").pop() || file.path,
        path: file.path,
        language: languageFor(file.path),
        content: file.content,
      }));
      validateProjectFiles(generatedFiles);
      if (mode === "create" && generatedFiles.some(item => currentFiles.some(existing => existing.path === item.path))) {
        throw new Error("Create mode cannot overwrite an existing project file. Use a new workspace or switch to Modify mode.");
      }
      const nextFiles = generatedFiles;
      setFiles(nextFiles);
      setActivePath(generatedFiles[0]?.path || nextFiles[0]?.path || "");
      setCode(generatedFiles[0]?.content || nextFiles[0]?.content || "");
      setMode("modify");
      const summary = "Phase 6 " + generationMode + " draft generated · " +
        result.progress.files + " files · " + result.progress.substantiveLines +
        " substantive lines · " + result.progress.calls + " model calls · repeated-line ratio " +
        result.repeatedLineRatio.toFixed(3) + " · repair attempts " + result.progress.repairAttempts +
        ". Browser-side structural validation ran; execution-backed project tests are still required, so generation alone is not a pass.";
      setChatMessages(old => [...old, { role: "user", text: prompt.trim() }, { role: "assistant", text: summary }]);
      setAiReply(summary);
    } catch (error) {
      setAiReply(error instanceof Error ? error.message : "Local multi-file generation fail ho gayi.");
    } finally { setModelBusy(false); }
  }
  function analyzeCurrentPrompt() {
    if (prompt.trim().length < 8) { setAiReply("Prompt kam az kam 8 characters ka likhein."); return; }
    const plan = analyzePrompt(prompt, project);
    setAiReply(formatPromptPlan(plan));
  }
  function generateProject() {
    if (prompt.trim().length < 8) { setAiReply("Prompt kam az kam 8 characters ka likhein."); return; }
    setBusy(true);
    try {
      const plan = analyzePrompt(prompt, project);
      const request = prompt.trim() + "\n\nProject plan:\n" + formatPromptPlan(plan);
      const target = inferBrowserTarget(prompt);
      if (target !== "web") {
        setAiReply("Is waqt server ya installed AI model nahi hai. Browser-only mode mein abhi Web projects aur built-in offline templates supported hain. Aap Web project ka prompt dein; Android/Flutter/Backend build ke liye baad mein dedicated runtime chahiye hoga.");
        return;
      }
      const generated = generateBrowserWebsite(project || "My Website", request).map(item => ({
        path: item.path, name: item.name, language: item.language, content: item.content
      }));
      setProject(project.trim() || "My Website");
      setFiles(generated); setActivePath(generated[0].path); setCode(generated[0].content);
      setMode("modify");
      setChatMessages(old => [...old, { role: "user", text: prompt.trim() }, { role: "assistant", text: "Browser-only offline website scaffold created. This is a deterministic template, not AI model output." }]);
      setPrompt("");
      setAiReply("Offline website project tayyar hai: " + generated.length + " files. Preview, edit aur ZIP export browser mein hi kaam karte hain. Ye trained AI generation nahi hai.");
    } catch (error) {
      setAiReply(error instanceof Error ? error.message : "Offline project scaffold nahi ban saka.");
    } finally { setBusy(false); }
  }
  function inferBrowserTarget(value: string): string {
    if (/\b(android|kotlin|gradle)\b/i.test(value)) return "android";
    if (/\b(flutter|dart)\b/i.test(value)) return "flutter";
    if (/\b(ios|swift|xcode)\b/i.test(value)) return "ios";
    if (/\b(backend|api server|node\.js|express)\b/i.test(value)) return "backend";
    if (/\b(sqlite|database|sql schema)\b/i.test(value)) return "database";
    if (/\b(game|canvas game)\b/i.test(value)) return "games";
    if (/\b(desktop|electron)\b/i.test(value)) return "desktop";
    return "web";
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
    try { validateProjectFiles(current); } catch (error) { setAiReply(error instanceof Error ? error.message : "Project ZIP validation failed."); return; }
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
      <a className="github-link" href="https://github.com/myrules3377/Website-" target="_blank" rel="noreferrer" aria-label="Open project repository"><Github size={16}/> <span>GitHub</span></a>
      <div className="engine-status"><i className="status-dot"/><span>Browser-only · No server required</span></div>
      <div className="language-control"><span>{copy.language}</span><select value={uiLanguage} onChange={event => { setUiLanguage(event.target.value as any); localStorage.setItem("studio-ui-language", event.target.value); }} aria-label="Interface language"><option value="roman">Roman Urdu</option><option value="en">English</option><option value="ur">اردو</option></select></div>
      <button className="new-workspace-top" disabled={modelBusy} onClick={newWorkspace} title="New workspace"><Plus size={15}/> New tab</button>
    </header>
    <nav className="workspace-tabs" aria-label="Project workspaces">
      {workspaceTabs.map(tab => <div className={tab.id === activeWorkspaceId ? "workspace-tab active" : "workspace-tab"} key={tab.id}>
        <button className="workspace-tab-select" disabled={modelBusy} onClick={() => switchWorkspace(tab.id)} title={tab.name}><Code2 size={13}/><span>{tab.name}</span></button>
        {workspaceTabs.length > 1 && <button className="workspace-tab-close" disabled={modelBusy} onClick={() => closeWorkspace(tab.id)} aria-label={"Close " + tab.name}>×</button>}
      </div>)}
      <button className="workspace-tab-add" disabled={modelBusy} onClick={newWorkspace} aria-label="New project tab"><Plus size={15}/></button>
    </nav>
    <div className="workspace">
      {showFiles && <><button className="sidebar-backdrop" aria-label="Close file explorer" onClick={() => setShowFiles(false)}/><aside className="file-sidebar">
        <div className="side-heading"><span>{copy.explorer}</span><div className="side-heading-actions"><button disabled={modelBusy} onClick={addFile} title="Add file" aria-label="Add file"><Plus size={15}/></button><button className="sidebar-close" onClick={() => setShowFiles(false)} title="Close file explorer" aria-label="Close file explorer"><X size={15}/></button></div></div>
        <div className="project-row"><Folder size={15}/><input disabled={modelBusy} aria-label="Project name" value={project} onChange={event => setProject(event.target.value)}/></div>
        <div className="project-actions"><button disabled={modelBusy} onClick={createProject}><Plus size={13}/> New</button><button onClick={saveProject}><Save size={13}/> Save local</button></div>
        <select className="project-picker" disabled={modelBusy} aria-label="Open saved project" value="" onChange={event => loadProject(event.target.value)}><option value="">Open saved project…</option>{Object.keys(savedProjects).map(name => <option key={name} value={name}>{name} ({savedProjects[name].length})</option>)}</select>
        {Object.entries(groups).map(([group, items]) => <div className="file-group" key={group}><div className="group-label"><ChevronDown size={13}/><Folder size={13}/>{group.toUpperCase()}</div>{items.map(file => <button className={file.path === activePath ? "file-row selected" : "file-row"} key={file.path} disabled={modelBusy} onClick={() => selectFile(file)}><FileCode2 size={14}/>{file.name}</button>)}</div>)}
        {!files.length && <div className="empty-workspace"><Code2 size={24}/><p>Prompt likhein aur supported offline website scaffold banayein.</p></div>}
        <div className="sidebar-foot"><Smartphone size={13}/> Local device storage · No backend</div>
      </aside></>}
      <main className="main-area">
        <div className="project-toolbar"><div className="crumb"><button className="icon-btn mobile-only" onClick={() => setShowFiles(!showFiles)}><Menu size={17}/></button><span>Project</span><ChevronRight size={13}/><b>{project || "Untitled project"}</b><ChevronRight size={13}/><span>{active?.name || "No file selected"}</span></div>
          <div className="toolbar-actions"><button className="subtle-btn" disabled={!files.length} onClick={saveDraft}>Save draft</button><button className="subtle-btn" disabled={!files.length} onClick={saveProject}>Save project</button><button className="subtle-btn" disabled={!active} onClick={() => void navigator.clipboard?.writeText(code).then(() => setAiReply("Code copied."), () => setAiReply("Clipboard permission unavailable."))}>Copy code</button><button className="primary-btn" disabled={!files.length} onClick={exportProject}><Download size={14}/> ZIP</button></div>
        </div>
        <div className="editor-tabs"><div className="tab-active"><FileCode2 size={14}/>{active?.name || "Welcome"}</div><div className="tab-fill"/><button className="subtle-btn" onClick={() => setPreview(!preview)}><Globe2 size={13}/>{preview ? "Hide preview" : "Preview"}</button></div>
        <div className={preview ? "editor-preview split" : "editor-preview"}><section className="editor-pane">{active ? <><div className="pane-label"><span><Code2 size={13}/>{active.path}</span><span>Editable source · Auto-saved locally</span></div><Suspense fallback={<div className="editor-loading">Loading editor…</div>}><CodeEditor value={code} language={active.language} onChange={setCode} readOnly={modelBusy}/></Suspense></> : <div className="empty-workspace new-project-empty"><Crown size={32}/><h2>Start your new project</h2><p>Yeh workspace abhi blank hai. Apna idea neeche likhein ya File Explorer se pehli file banayein.</p><textarea disabled={modelBusy} value={prompt} onChange={event => setPrompt(event.target.value)} placeholder="Misal: Create a complete website with Calculator, To-Do and Notes Manager…" aria-label="New project prompt"/><button className="primary-btn" onClick={generateProject} disabled={busy || prompt.trim().length < 8}><Sparkles size={14}/>{busy ? copy.working : copy.build}</button><button className="subtle-btn first-file-button" onClick={addFile}><Plus size={14}/> Create first file</button></div>}</section>
          {preview && <section className="preview-pane"><div className="pane-label"><span><Globe2 size={13}/>Live preview</span></div><iframe title="Project preview" sandbox="allow-scripts" srcDoc={previewDoc}/></section>}
        </div>
        <section className="bottom-panel"><div className="panel-title"><Code2 size={15}/> {copy.workbench}<span className="muted">· Browser-only offline tools</span><span className="tab-fill"/><span className="local-pill">NO SERVER · NO HTTP · OFFLINE</span></div>
          <div className="assistant-panel"><div className="assistant-head"><div className="ai-icon"><Sparkles size={17}/></div><div><strong>Apna project idea yahan likhein</strong><small>Apna verified model selected file context ke saath task draft karega. Output alag file mein aayega; source tab tak nahi badlega jab tak aap review karke khud apply na karein.</small></div></div>
            <div className="conversation-feed" aria-live="polite">{chatMessages.map((message,index)=><div className={"chat-message "+message.role} key={index}><strong>{message.role === "user" ? "You" : "Code Studio"}</strong><p>{message.text}</p></div>)}<div className="chat-message assistant"><strong>Code Studio</strong><p>{aiReply}</p></div></div>
            <div className="prompt-controls own-model-controls">
              <span className="model-bundle-label">Built-in own model · automatic load</span>
              <span className="muted">{modelStatus}</span>
              <label htmlFor="phase6-mode">Phase 6</label>
              <select id="phase6-mode" value={generationMode} onChange={event => setGenerationMode(event.target.value as "multi-file" | "long-code")} disabled={modelBusy}>
                <option value="multi-file">Multi-file project</option><option value="long-code">Long code · 5,001+ lines</option>
              </select>
              <label htmlFor="model-token-limit">Tokens</label>
              <select id="model-token-limit" value={modelTokens} onChange={event => setModelTokens(Number(event.target.value))} disabled={modelBusy}>
                <option value={16}>16</option><option value={32}>32</option><option value={64}>64</option><option value={128}>128</option><option value={256}>256</option>
              </select>
              <button className="subtle-btn" onClick={generateWithOwnModel} disabled={!browserModel || modelBusy || !prompt.trim()}>{modelBusy ? "Model running…" : "Run task on my model"}</button>
            </div>
            <div className="prompt-controls"><label htmlFor="target-select">Platform</label><select id="target-select" value="web" disabled><option value="web">Web · Browser-only</option></select><label htmlFor="mode-select">Mode</label><select id="mode-select" value={mode} onChange={event => setMode(event.target.value as any)}><option value="create">New project</option><option value="modify">Manual edit</option></select></div>
            <div className="prompt-row"><textarea disabled={modelBusy} value={prompt} onChange={event => setPrompt(event.target.value)} placeholder="Misal: Create a complete Premium Notes Manager Website with search, categories, pinning and localStorage…" aria-label="Offline project prompt"/><div className="prompt-buttons"><button className="primary-btn" disabled={busy} onClick={generateProject}><Sparkles size={14}/>{busy ? copy.working : copy.build}</button><button className="subtle-btn" disabled={busy || prompt.trim().length < 8} onClick={analyzeCurrentPrompt}>Analyze prompt</button><button className="subtle-btn" disabled={!files.length} onClick={analyzeProject}>Analyze project</button><button className="subtle-btn" disabled={!files.length} onClick={validateProject}>Check files</button></div></div>
            <details className="context-details"><summary>Offline mode & capability status</summary><p>Is build mein koi local HTTP engine, API endpoint, server connection ya model installer nahi hai. Own-model inference browser mein local CPU par chalta hai. ZIP import ke baad generation ke liye server ya online AI API nahi chahiye. Model output raw draft hai, quality-certified code nahi. Pehli visit ke baad service worker app shell cache kar sakta hai.</p><ul>{capabilityList.map(item => <li key={item.id}><strong>{item.label}:</strong> {item.level} — {item.evidence}</li>)}</ul></details>
          </div>
        </section>
      </main>
    </div>
    <footer className="statusbar"><span>● VIP Offline Coding Workspace</span><span><Activity size={12}/> Local storage active</span><span className="status-spacer"/><span>{files.length} files · {mode === "create" ? "New project" : "Manual edit"}</span></footer>
  </div>;
}
