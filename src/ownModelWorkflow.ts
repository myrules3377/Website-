export type WorkflowFile = { path: string; content: string };
export type OwnModelTaskInput = {
  task: string;
  projectName: string;
  mode: "create" | "modify";
  files: WorkflowFile[];
  activePath: string;
};

const MAX_FILES = 200;
const MAX_FILE_BYTES = 2 * 1024 * 1024;
const MAX_PROJECT_BYTES = 10 * 1024 * 1024;

export function isSafeProjectPath(path: string): boolean {
  if (!path || path.length > 240 || path.startsWith("/") || path.includes("\\") || /[\u0000-\u001f:\u007f]/.test(path)) return false;
  const parts = path.split("/");
  return parts.every(part => part.length > 0 && part !== "." && part !== "..");
}

export function validateProjectFiles(files: WorkflowFile[]): { fileCount: number; totalBytes: number } {
  if (!Array.isArray(files) || files.length === 0) throw new Error("Project has no files to export.");
  if (files.length > MAX_FILES) throw new Error("Project exceeds the 200-file export limit.");
  const paths = new Set<string>();
  let totalBytes = 0;
  for (const file of files) {
    if (!isSafeProjectPath(file.path)) throw new Error("Unsafe project file path: " + file.path);
    if (paths.has(file.path)) throw new Error("Duplicate project file path: " + file.path);
    paths.add(file.path);
    const size = new TextEncoder().encode(file.content).byteLength;
    if (size > MAX_FILE_BYTES) throw new Error("Project file exceeds the 2 MB limit: " + file.path);
    totalBytes += size;
    if (totalBytes > MAX_PROJECT_BYTES) throw new Error("Project exceeds the 10 MB ZIP export limit.");
  }
  return { fileCount: files.length, totalBytes };
}

export function buildOwnModelTaskPrompt(input: OwnModelTaskInput): string {
  const task = input.task.trim();
  if (!task) throw new Error("Write a task before running your own model.");
  if (task.length > 4000) throw new Error("Task is too long; keep it under 4,000 characters.");
  const projectName = input.projectName.trim().slice(0, 80) || "Untitled project";
  const active = input.files.find(file => file.path === input.activePath);
  const fileContext = active
    ? "\nActive file: " + active.path + "\nCurrent file excerpt: " + active.content.replace(/\s+/g, " ").slice(0, 180)
    : "\nNo active source file is selected.";
  // The V3 checkpoint has a 128-token context window. Keep task text last so
  // runtime-side context truncation preserves the user's actual instruction.
  return "Project " + projectName + ". Mode " + input.mode + "." + fileContext +
    "\nUser task: " + task + "\nReturn a concise draft only. Do not claim tests ran.";
}

export const MIN_USEFUL_MODEL_TOKENS = 8;

export function assertNonEmptyModelOutput(output: string, generatedTokens: number): string {
  if (!Number.isInteger(generatedTokens) || generatedTokens < 1 || !output.trim()) {
    throw new Error("Model generation failed: no text was produced. No output draft was saved.");
  }
  if (generatedTokens < MIN_USEFUL_MODEL_TOKENS) {
    throw new Error(
      "Local checkpoint sirf " + generatedTokens + " token generate kar saka. Useful code draft ke liye kam az kam " +
      MIN_USEFUL_MODEL_TOKENS + " tokens chahiye. Checkpoint ki coding capability abhi verified nahi; koi incomplete draft save nahi kiya gaya."
    );
  }
  return output.trim();
}

export function createOwnModelOutputFile(output: string): WorkflowFile {
  return {
    path: "model-output.md",
    content: "# Own model output\n\n" + (output || "(Model returned no text.)") +
      "\n\n---\nRaw model output; review before applying to project files.\n",
  };
}
