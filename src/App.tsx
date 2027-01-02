import { lazy, Suspense, useEffect, useMemo, useState } from "react";
import { strToU8, zipSync } from "fflate";
import { generateWithBrowserModel, loadBrowserModel, type BrowserModel } from "./browserModelRuntime";
import { generateBrowserWebsite } from "./browserGenerator";
import { generateWorldwideWeatherApp } from "./worldwideWeatherTemplate";
import { generateCoinCollectorGame } from "./gameTemplate";
import { buildOwnModelTaskPrompt, assertNonEmptyModelOutput, isSafeProjectPath, validateProjectFiles } from "./ownModelWorkflow";
import { Activity, ChevronDown, ChevronRight, Code2, Crown, Download, FileCode2, Folder, Globe2, Menu, MessageCircle, Moon, Network as NetworkIcon, Plus, Save, Smartphone, Sparkles, Sun, X } from "lucide-react";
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
  const [activeMobileView, setActiveMobileView] = useState<"chat" | "workspace" | "network">("chat");
  const [lightTheme, setLightTheme] = useState<boolean>(() => safeRead("vip-studio-light-theme", false));
  const [busy, setBusy] = useState(false);
  const [aiReply, setAiReply] = useState("Offline workspace tayyar hai. Prompt se web ya Android project scaffold banayein, ya files manually edit karein.");
  const [browserModel, setBrowserModel] = useState<BrowserModel | null>(null);
  const [modelBusy, setModelBusy] = useState(false);
  const [modelStatus, setModelStatus] = useState("Loading your built-in model…");
  const [streamingText, setStreamingText] = useState("");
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

  useEffect(() => { safeWrite("vip-studio-light-theme", lightTheme); }, [lightTheme]);

  useEffect(() => {
    let cancelled = false;
    const loadBundledModel = async () => {
      try {
        const cacheName = "own-model-bundle-v1";
        const cache = "caches" in window ? await caches.open(cacheName) : null;
        const modelUrl = new URL("models/own-model.zip", window.location.href).toString();
        let response = cache ? await cache.match(modelUrl) : undefined;
        if (!response) {
          response = await fetch(modelUrl, { cache: "no-cache" });
          if (!response.ok) throw new Error("Built-in model package was not found in this website build.");
          if (cache) await cache.put(modelUrl, response.clone());
        }
        const blob = await response.blob();
        const modelFile = Object.assign(blob, { name: "built-in-own-model.zip" });
        const loaded = await loadBrowserModel(modelFile);
        if (cancelled) return;
        setBrowserModel(loaded);
        setModelStatus(loaded.manifest.training_origin === "random_initialization" ? "Checkpoint loaded and hash verified, but weights are random-initialized — not a trained coding model." : "Trained checkpoint loaded · coding quality still requires benchmark verification.");
        setAiReply(loaded.manifest.training_origin === "random_initialization" ? "Model package load hua hai, lekin yeh random-initialized checkpoint hai. Meaningful code generation ke liye verified training zaroori hai." : "Built-in checkpoint load ho gaya. Generation quality benchmark se verify honi baqi hai.");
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
    if (!isSafeProjectPath(path) || files.some(file => file.path === path)) { setAiReply("File path invalid hai ya pehle se mojood hai."); return; }
    const file = { name: path.split("/").pop()!, path, language: languageFor(path), content: "" };
    setFiles(old => [...old, file]); setActivePath(path); setCode("");
  }
  function selectFile(file: FileItem) { setActivePath(file.path); setCode(file.content); if (window.matchMedia("(max-width: 600px)").matches) setShowFiles(false); }
  async function generateWithOwnModel() {
    if (browserModel?.manifest.training_origin === "random_initialization") { setAiReply("Generation blocked: current checkpoint random-initialized hai, trained model nahi. Dataset validation aur actual training ke baad verified checkpoint integrate karna hoga."); return; }
    if (!browserModel) { setAiReply("Built-in model abhi load nahi hua; status check karein."); return; }
    const task = prompt.trim();
    if (!task) { setAiReply("Model prompt likhein."); return; }
    const previousPath = activePath;
    const previousCode = code;
    const outputPath = "model-output.md";
    let streamed = "";
    setModelBusy(true);
    setStreamingText("");
    setChatMessages(old => [...old, { role: "user", text: task }]);
    setAiReply("Aapka message local model ko bhej diya gaya hai. Model jawab dega to text live nazar aayega…");
    try {
      const currentFiles = files.map(file => file.path === activePath ? { ...file, content: code } : file);
      const modelPrompt = buildOwnModelTaskPrompt({ task, projectName: project, mode, files: currentFiles, activePath });
      const tokenBudget = Math.min(browserModel.manifest.limits.max_new_tokens_per_request, 64);
      const result = await generateWithBrowserModel(browserModel, modelPrompt, tokenBudget, (_generated, partialText) => {
        streamed = partialText;
        const draft = "# Own model output\\n\\n" + partialText;
        setStreamingText(partialText);
        setActivePath(outputPath);
        setActiveMobileView("workspace");
        setMode("modify");
        setCode(draft);
        setFiles(old => old.some(file => file.path === outputPath)
          ? old.map(file => file.path === outputPath ? { ...file, content: draft } : file)
          : [...old, { path: outputPath, name: "model-output.md", language: "markdown", content: draft }]);
        setAiReply("Local model code/text stream ho raha hai…");
      });
      const output = assertNonEmptyModelOutput(result.text, result.generatedTokens);
      const finalContent = "# Own model output\\n\\n" + output + "\\n\\n---\\nRaw local model output; review before applying to project files.\\n";
      setFiles(old => old.some(file => file.path === outputPath)
        ? old.map(file => file.path === outputPath ? { ...file, content: finalContent } : file)
        : [...old, { path: outputPath, name: "model-output.md", language: "markdown", content: finalContent }]);
      setActivePath(outputPath); setCode(finalContent); setMode("modify");
      setStreamingText("");
      setChatMessages(old => [...old, { role: "assistant", text: output }]);
      setPrompt("");
      setAiReply("Local model draft complete · " + result.generatedTokens + " tokens · " + result.elapsedMs + " ms · " + result.tokensPerSecond + " tokens/sec. Output editor mein live likha gaya. Source files review ke baghair change nahi hui.");
    } catch (error) {
      setStreamingText("");
      if (!streamed) {
        setFiles(old => old.filter(file => file.path !== outputPath));
        setActivePath(previousPath); setCode(previousCode);
      }
      const message = error instanceof Error ? error.message : "Local model inference fail ho gaya.";
      setChatMessages(old => [...old, { role: "assistant", text: streamed ? "Generation ruk gayi. Partial draft editor mein hai; review zaroor karein. " + message : "Is prompt par model ne koi code/text generate nahi kiya. Checkpoint ki generation quality abhi pending hai. " + message }]);
      setAiReply(message);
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
      if (target === "games") {
        const generated = generateCoinCollectorGame(project || "Coin Quest");
        setProject(project.trim() || "Coin Quest");
        setFiles(generated); setActivePath(generated[0].path); setCode(generated[0].content);
        setMode("modify"); setPreview(true);
        setChatMessages(old => [...old, { role: "user", text: prompt.trim() }, { role: "assistant", text: "Playable 2D Coin Collector starter created from the built-in offline game template. This is not output from the trained model." }]);
        setPrompt("");
        setAiReply("2D game ready: 3 files created. Preview mein Start game dabayein; keyboard arrows/A-D aur mobile touch buttons se player move hota hai. Coin collect karke score barhayein. Yeh deterministic offline template hai, trained-model generation nahi.");
        return;
      }
      if (target !== "web") {
        setAiReply("Is waqt browser-only mode mein Web projects aur built-in 2D game template supported hain. Android/Flutter/Backend build ke liye dedicated runtime chahiye hoga.");
        return;
      }
      const generated = (/\b(weather|forecast|temperature|mausam)\b/i.test(prompt.trim()) ? generateWorldwideWeatherApp(project || "Worldwide Weather VIP") : generateBrowserWebsite(project || "My Website", request)).map(item => ({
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

  return <div className={"app-shell mobile-" + activeMobileView + "-mode" + (lightTheme ? " light-theme" : "")}>
    <header className="topbar">
      <div className="brand-mark vip-mark"><Crown size={20}/><span>VIP</span></div>
      <div className="brand-copy"><strong>MY OWN <i className="vip-word">VIP</i><span> / AI CODE STUDIO</span></strong><small>YOUR PRIVATE OFFLINE DEVELOPMENT WORKSPACE</small></div>
      <div className="top-spacer"/>
      <div className="engine-status"><i className="status-dot"/><span>Browser-only · No server required</span></div>
      <div className="language-control"><span>{copy.language}</span><select value={uiLanguage} onChange={event => { setUiLanguage(event.target.value as any); localStorage.setItem("studio-ui-language", event.target.value); }} aria-label="Interface language"><option value="roman">Roman Urdu</option><option value="en">English</option><option value="ur">اردو</option></select></div>
      <button className="theme-toggle" onClick={() => setLightTheme(value => !value)} title={lightTheme ? "Switch to dark theme" : "Switch to light theme"}>{lightTheme ? <Moon size={15}/> : <Sun size={15}/>}<span>{lightTheme ? "Dark" : "Light"}</span></button>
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
        {!files.length && <div className="empty-workspace"><Code2 size={24}/><p>Prompt likhein aur supported offline website scaffold banayein.</p></div>}
        <div className="sidebar-foot"><Smartphone size={13}/> Local device storage · No backend</div>
      </aside></>}
      <main className="main-area">
        {activeMobileView === "network" && <section className="network-dashboard" aria-label="Model network and training overview">
          <div className="network-hero"><div className="network-kicker"><NetworkIcon size={15}/> OWN MODEL NETWORK</div><h1>Model intelligence map</h1><p>Local browser inference · Private workspace · No hosted AI connection</p><div className="network-live"><i className={browserModel ? "network-pulse ready" : "network-pulse"}/>{browserModel ? (browserModel.manifest.training_origin === "random_initialization" ? "Checkpoint loaded · NOT TRAINED" : "Trained checkpoint loaded · quality pending") : "Waiting for local model package"}</div></div>
          <div className="network-metrics">
            <article><strong>28</strong><span>Registered skills</span></article><article><strong>200</strong><span>Coding lessons</span></article><article><strong>700</strong><span>Reasoning records</span></article><article><strong>34</strong><span>Verified answer packets</span></article>
          </div>
          <div className="network-visual-card"><div className="network-card-head"><div><strong>Offline inference network</strong><small>Transformer layers · attention · feed-forward blocks</small></div><span className="network-chip">LOCAL ONLY</span></div>
            <div className="network-visual"><svg viewBox="0 0 340 210" role="img" aria-label="Conceptual diagram of tokenizer, transformer layers and output"><g className="network-lines"><path d="M45 105 L115 48 L170 105 L225 48 L295 105 M45 105 L115 162 L170 105 L225 162 L295 105 M115 48 L225 48 M115 162 L225 162 M115 48 L115 162 M225 48 L225 162 M170 105 L170 28 M170 105 L170 182"/></g><g className="network-nodes"><circle cx="45" cy="105" r="17"/><circle cx="115" cy="48" r="14"/><circle cx="115" cy="162" r="14"/><circle cx="170" cy="105" r="22"/><circle cx="225" cy="48" r="14"/><circle cx="225" cy="162" r="14"/><circle cx="295" cy="105" r="17"/></g><g className="network-node-labels"><text x="45" y="137" textAnchor="middle">Input</text><text x="115" y="22" textAnchor="middle">Tokens</text><text x="115" y="190" textAnchor="middle">KV cache</text><text x="170" y="109" textAnchor="middle">AI</text><text x="225" y="22" textAnchor="middle">Layer 1</text><text x="225" y="190" textAnchor="middle">Layer 2</text><text x="295" y="137" textAnchor="middle">Output</text></g></svg></div>
          </div>
          <div className="network-model-card"><div><span>MODEL STATUS</span><strong>{browserModel ? (browserModel.manifest.training_origin === "random_initialization" ? "Loaded · NOT TRAINED" : "Loaded · quality pending") : "Not loaded yet"}</strong><small>{modelStatus}</small></div><div><span>ARCHITECTURE</span><strong>{browserModel ? "Transformer V3" : "Awaiting package"}</strong><small>{browserModel ? `${browserModel.manifest.model_config.layers} layers · ${browserModel.manifest.model_config.width} width · ${browserModel.manifest.model_config.context_length} context` : "Model package is loaded automatically at startup"}</small></div><div><span>TRAINING</span><strong>Checkpoint: random initialization</strong><small>Package integrity passed; this does not prove successful training or coding ability.</small></div></div>
          <p className="network-footnote">Data coverage is not the same as model intelligence. The 200 coding lessons and 700 reasoning records were included in the training workflow; model output remains experimental and must be reviewed.</p>
        </section>}
        <div className="project-toolbar"><div className="crumb"><button className="icon-btn mobile-only" onClick={() => setShowFiles(!showFiles)}><Menu size={17}/></button><span>Project</span><ChevronRight size={13}/><b>{project || "Untitled project"}</b><ChevronRight size={13}/><span>{active?.name || "No file selected"}</span></div>
          <div className="toolbar-actions"><button className="subtle-btn" disabled={!files.length} onClick={saveDraft}>Save draft</button><button className="subtle-btn" disabled={!files.length} onClick={saveProject}>Save project</button><button className="subtle-btn" disabled={!active} onClick={() => void navigator.clipboard?.writeText(code).then(() => setAiReply("Code copied."), () => setAiReply("Clipboard permission unavailable."))}>Copy code</button><button className="primary-btn" disabled={!files.length} onClick={exportProject}><Download size={14}/> ZIP</button></div>
        </div>
        <div className="editor-tabs"><div className="tab-active"><FileCode2 size={14}/>{active?.name || "Welcome"}</div><div className="tab-fill"/><button className="subtle-btn" onClick={() => setPreview(!preview)}><Globe2 size={13}/>{preview ? "Hide preview" : "Preview"}</button></div>
        <div className={preview ? "editor-preview split" : "editor-preview"}><section className="editor-pane">{active ? <><div className="pane-label"><span><Code2 size={13}/>{active.path}</span><span>Editable source · Auto-saved locally</span></div><Suspense fallback={<div className="editor-loading">Loading editor…</div>}><CodeEditor value={code} language={active.language} onChange={setCode}/></Suspense></> : <div className="empty-workspace new-project-empty"><Crown size={32}/><h2>Start your new project</h2><p>Yeh workspace abhi blank hai. Apna idea neeche likhein ya File Explorer se pehli file banayein.</p><textarea value={prompt} onChange={event => setPrompt(event.target.value)} placeholder="Misal: Create a complete website with Calculator, To-Do and Notes Manager…" aria-label="New project prompt"/><button className="primary-btn" onClick={generateProject} disabled={busy || prompt.trim().length < 8}><Sparkles size={14}/>{busy ? copy.working : copy.build}</button><button className="subtle-btn first-file-button" onClick={addFile}><Plus size={14}/> Create first file</button></div>}</section>
          {preview && <section className="preview-pane"><div className="pane-label"><span><Globe2 size={13}/>Live preview</span></div><iframe title="Project preview" sandbox="allow-scripts" srcDoc={previewDoc}/></section>}
        </div>
        <section className="bottom-panel"><div className="panel-title"><Code2 size={15}/> {copy.workbench}<span className="muted">· Browser-only offline tools</span><span className="tab-fill"/><span className="local-pill">NO SERVER · NO HTTP · OFFLINE</span></div>
          <div className="assistant-panel"><div className="assistant-head"><div className="ai-icon"><Sparkles size={17}/></div><div><strong>Apna project idea yahan likhein</strong><small>Message bhejein aur local model ka output editor mein live likhta dekhein. Generated draft alag file mein rahega; source files review ke baghair change nahi hongi.</small></div></div>
            <div className="conversation-feed" aria-live="polite">{chatMessages.map((message,index)=><div className={"chat-message "+message.role} key={index}><strong>{message.role === "user" ? "You" : "Code Studio"}</strong><p>{message.text}</p></div>)}<div className="chat-message assistant"><strong>Code Studio</strong><p>{aiReply}</p></div>{streamingText && <div className="chat-message assistant streaming-message"><strong>VIP Model · Live output</strong><p>{streamingText}</p></div>}{modelBusy && !streamingText && <div className="chat-message assistant thinking-message"><strong>VIP Model</strong><p>Soch raha hai aur jawab tayyar kar raha hai…</p></div>}</div>
            <div className="prompt-controls own-model-controls">
              <span className="model-bundle-label">Built-in own model · automatic load</span>
              <span className="muted">{modelStatus}</span>
              <button className="primary-btn think-build-btn" onClick={generateWithOwnModel} disabled={!browserModel || browserModel.manifest.training_origin === "random_initialization" || modelBusy || !prompt.trim()}>{modelBusy ? "Thinking & writing…" : "✦ Think & Build"}</button>
            </div>
            <div className="prompt-controls"><label htmlFor="target-select">Platform</label><select id="target-select" value="web" disabled><option value="web">Web · Browser-only</option></select><label htmlFor="mode-select">Mode</label><select id="mode-select" value={mode} onChange={event => setMode(event.target.value as any)}><option value="create">New project</option><option value="modify">Manual edit</option></select></div>
            <div className="prompt-row"><textarea value={prompt} onChange={event => setPrompt(event.target.value)} onKeyDown={event => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); void generateWithOwnModel(); } }} placeholder="Apna prompt likhein… Enter se send karein, Shift+Enter se new line" aria-label="Offline project prompt"/><div className="prompt-buttons"><button className="primary-btn" disabled={busy} onClick={generateProject}><Sparkles size={14}/>{busy ? copy.working : "Build template"}</button><button className="subtle-btn" disabled={busy || prompt.trim().length < 8} onClick={analyzeCurrentPrompt}>Analyze prompt</button><button className="subtle-btn" disabled={!files.length} onClick={analyzeProject}>Analyze project</button><button className="subtle-btn" disabled={!files.length} onClick={validateProject}>Check files</button></div></div>
            <details className="context-details"><summary>Offline mode & capability status</summary><p>Model website ke saath built-in hai aur startup par automatically load hota hai. Manual model ZIP upload/import ka koi option nahi hai. Project ZIP export sirf aapke source-code backup ke liye hai. Own-model inference browser ke local CPU par chalta hai; output raw draft hai, quality-certified code nahi. Pehli visit ke baad service worker app shell cache kar sakta hai.</p><ul>{capabilityList.map(item => <li key={item.id}><strong>{item.label}:</strong> {item.level} — {item.evidence}</li>)}</ul></details>
          </div>
        </section>
      </main>
    </div>
    <nav className="mobile-primary-nav" aria-label="Main sections">
      <button className={activeMobileView === "chat" ? "active" : ""} onClick={() => setActiveMobileView("chat")}><MessageCircle size={18}/><span>Chat</span></button>
      <button className={activeMobileView === "workspace" ? "active" : ""} onClick={() => setActiveMobileView("workspace")}><Code2 size={18}/><span>Workspace</span></button>
      <button className={activeMobileView === "network" ? "active" : ""} onClick={() => setActiveMobileView("network")}><NetworkIcon size={18}/><span>Network</span></button>
    </nav>
    <footer className="statusbar"><span>● VIP Offline Coding Workspace</span><span><Activity size={12}/> Local storage active</span><span className="status-spacer"/><span>{files.length} files · {mode === "create" ? "New project" : "Manual edit"}</span></footer>
  </div>;
}
