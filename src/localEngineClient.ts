export type LocalRuntimeStatus = {
  engine_ready: boolean;
  compatible_model_server_connected: boolean;
  owned_model: {
    manifest_valid: boolean;
    weights_present: boolean;
    checkpoint_verified: boolean;
    ready: boolean;
    manifest_error?: string | null;
  };
  generation_ready: boolean;
};

export type OwnModelResult = {
  model_name: string;
  architecture: string;
  training_steps?: number;
  reasoning_mode?: "fast" | "deep";
  reasoning_passes?: number;
  reasoning_method?: string;
  tool_verified?: boolean;
  tool_category?: string | null;
  review_fallback_used?: boolean;
  output: string;
  warning: string;
};

export function normalizeEngineUrl(value: string): string {
  const parsed = new URL(value.trim());
  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
    throw new Error("Local engine URL must use HTTP or HTTPS.");
  }
  return parsed.toString().replace(/\/$/, "");
}

export async function getLocalRuntimeStatus(baseUrl: string): Promise<LocalRuntimeStatus> {
  const base = normalizeEngineUrl(baseUrl);
  const response = await fetch(base + "/runtime/status", { method: "GET", headers: { Accept: "application/json" } });
  if (!response.ok) throw new Error("Local engine status request failed (" + response.status + ").");
  const data = await response.json() as LocalRuntimeStatus;
  if (!data || typeof data.engine_ready !== "boolean" || !data.owned_model) {
    throw new Error("Local engine returned an invalid status response.");
  }
  return data;
}

export type OwnModelInstallResult = {
  installed: boolean;
  model_name: string;
  checkpoint_sha256: string;
  ready: boolean;
  message: string;
  files_processed?: number;
};

export async function installOwnedModelBundle(baseUrl: string, file: File): Promise<OwnModelInstallResult> {
  const base = normalizeEngineUrl(baseUrl);
  if (!file.name.toLowerCase().endsWith(".zip")) {
    throw new Error("Apna model bundle ZIP select karein; is mein model-manifest.json aur checkpoint dono hone chahiye.");
  }
  if (file.size < 1 || file.size > 512 * 1024 * 1024) {
    throw new Error("Selected model package 512 MB se kam hona chahiye.");
  }
  const response = await fetch(base + "/own-model/install", {
    method: "POST",
    headers: { "Content-Type": "application/zip", "X-Model-Filename": file.name, Accept: "application/json" },
    body: file,
  });
  const data = await response.json().catch(() => ({})) as Partial<OwnModelInstallResult> & { detail?: string };
  if (!response.ok) throw new Error(data.detail || "Model installation failed (" + response.status + ").");
  if (data.installed !== true || data.ready !== true || typeof data.checkpoint_sha256 !== "string") {
    throw new Error("Engine ne model installation verify nahi ki.");
  }
  return data as OwnModelInstallResult;
}

export async function runOwnedModel(
  baseUrl: string,
  prompt: string,
  reasoningMode: "fast" | "deep" = "deep",
): Promise<OwnModelResult> {
  const base = normalizeEngineUrl(baseUrl);
  const response = await fetch(base + "/own-model/generate", {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({ prompt, max_new_tokens: 256, temperature: 0.7, top_k: 40, reasoning_mode: reasoningMode }),
  });
  const data = await response.json().catch(() => ({})) as Partial<OwnModelResult> & { detail?: string };
  if (!response.ok) throw new Error(data.detail || "Owned model generation failed (" + response.status + ").");
  if (typeof data.output !== "string" || !data.output.trim()) throw new Error("Owned model returned an empty response.");
  return data as OwnModelResult;
}

export type OwnModelProjectResult = {
  project_name: string;
  summary: string;
  files: Array<{ path: string; content: string }>;
  file_count: number;
  total_bytes: number;
  model_name: string;
  checkpoint_sha256: string;
  saved: false;
  executed: false;
  warning: string;
};

export async function generateOwnedModelProject(
  baseUrl: string,
  request: { prompt: string; project_name: string; target: "web" | "python" | "android" | "fullstack" | "desktop" | "flutter" | "ios" | "games" | "backend" | "database"; mode: "create" | "modify"; existing_files: Array<{ path: string; content: string }> },
): Promise<OwnModelProjectResult> {
  const base = normalizeEngineUrl(baseUrl);
  const response = await fetch(base + "/own-model/project", {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({ ...request, max_new_tokens: 2048 }),
  });
  const data = await response.json().catch(() => ({})) as Partial<OwnModelProjectResult> & { detail?: string };
  if (!response.ok) throw new Error(data.detail || "Original model project generation failed (" + response.status + ").");
  if (!Array.isArray(data.files) || data.files.length === 0 || data.executed !== false || data.saved !== false) {
    throw new Error("Original model returned an invalid or unsafe project response.");
  }
  return data as OwnModelProjectResult;
}
