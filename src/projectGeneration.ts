import { isSafeProjectPath, validateProjectFiles, type WorkflowFile } from "./ownModelWorkflow";

export type GeneratedChunk = {
  path: string;
  content: string;
  action: "create" | "append" | "replace";
  done: boolean;
};
export type GenerationProgress = {
  calls: number;
  files: number;
  substantiveLines: number;
  done: boolean;
  repairAttempts: number;
};
export type GenerationResult = {
  files: WorkflowFile[];
  progress: GenerationProgress;
  repeatedLineRatio: number;
};
export type ChunkGenerator = (prompt: string, maxNewTokens: number) => Promise<string>;

const DEFAULT_MAX_CHUNKS = 512;
const MAX_SUPPORTED_CHUNKS = 10000;
const MAX_TOKENS_PER_CHUNK = 256;
const TARGET_LONG_CODE_LINES = 5001;

function substantiveLines(content: string): string[] {
  return content.split(/\r?\n/)
    .map(line => line.trim())
    .filter(line => line.length > 0)
    .filter(line => !/^(?:\/\/|#|\/\*|\*|\*\/|<!--|-->)/.test(line))
    .filter(line => !/^[{}()[\];,]+$/.test(line));
}

function parseChunk(raw: string): GeneratedChunk {
  const text = raw.trim().replace(/^\uFEFF/, "");
  let value: unknown;
  try {
    value = JSON.parse(text);
  } catch {
    throw new Error("Model chunk is not valid JSON. No project files were changed.");
  }
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new Error("Model chunk must be a JSON object.");
  }
  const item = value as Record<string, unknown>;
  if (typeof item.path !== "string" || !isSafeProjectPath(item.path)) {
    throw new Error("Model chunk contains an unsafe or missing relative file path.");
  }
  if (typeof item.content !== "string" || !item.content.trim()) {
    throw new Error("Model chunk content is empty or invalid.");
  }
  if (item.action !== "create" && item.action !== "append" && item.action !== "replace") {
    throw new Error("Model chunk action must be create, append or replace.");
  }
  if (typeof item.done !== "boolean") {
    throw new Error("Model chunk must include a boolean done field.");
  }
  return { path: item.path, content: item.content, action: item.action, done: item.done };
}

function summarize(files: WorkflowFile[]): { lines: number; repeatedLineRatio: number } {
  const lines = files.flatMap(file => substantiveLines(file.content));
  const counts = new Map<string, number>();
  for (const line of lines) counts.set(line, (counts.get(line) ?? 0) + 1);
  const repeated = [...counts.values()].reduce((sum, count) => sum + Math.max(0, count - 1), 0);
  return { lines: lines.length, repeatedLineRatio: lines.length ? repeated / lines.length : 0 };
}

function buildChunkPrompt(task: string, files: WorkflowFile[], targetLines: number, mode: "multi-file" | "long-code", repairFeedback: string): string {
  const summary = summarize(files);
  // Full manifest prevents older files from disappearing from project context.
  const manifest = files.map(file =>
    file.path + " (" + substantiveLines(file.content).length + " substantive lines, " +
    file.content.length + " chars)"
  ).join("\n");
  // Include several recent file tails so cross-file contracts remain visible.
  const recentContext = files.slice(-4).map(file =>
    file.path + " — recent source tail:\n" + file.content.slice(-900)
  ).join("\n\n");
  const projectMap = files.map(file => file.path).join(", ") || "(no files yet)";
  return [
    "Phase 6 project generation. Mode: " + mode,
    "This is one continuous project session. Preserve all prior files and contracts.",
    "Target substantive lines: " + targetLines + ". Current: " + summary.lines + ". Remaining: " + Math.max(0, targetLines - summary.lines) + ".",
    "Complete project file manifest:\n" + (manifest || "(none)"),
    "Known project paths: " + projectMap,
    "Recent source context:\n" + (recentContext || "(no source yet)"),
    repairFeedback ? "Validation feedback to fix:\n" + repairFeedback.slice(0, 2400) : "",
    "Original task (authoritative; do not silently narrow scope): " + task,
    "Maintain imports, exports, names, schemas, routes and APIs across all files. Never overwrite existing work unless validation feedback requires a targeted replace. Create new files for new modules. Append only when continuing the same file.",
    "Never use filler, TODOs, placeholders, repeated declarations, or claim tests passed. Keep paths safe and relative. Do not mark done until every requested feature and required file is present and validation feedback is resolved.",
    'Return exactly one JSON object and no Markdown fences. Schema: {"path":"safe/relative/path.ext","action":"create"|"append"|"replace","content":"source text","done":false}.',
    "Generate the next smallest coherent implementation chunk. Set done=true only when the complete requested project is ready for validation."
  ].filter(Boolean).join("\n\n");
}

export async function generateProjectInChunks(
  task: string,
  generator: ChunkGenerator,
  options: {
    mode: "multi-file" | "long-code";
    initialFiles?: WorkflowFile[];
    targetLines?: number;
    maxChunks?: number;
    maxNewTokens?: number;
    maxRepairAttempts?: number;
    validateProject?: (files: WorkflowFile[]) => Promise<{ passed: boolean; feedback: string }> | { passed: boolean; feedback: string };
    onProgress?: (progress: GenerationProgress) => void;
  },
): Promise<GenerationResult> {
  const cleanTask = task.trim();
  if (!cleanTask) throw new Error("Project task cannot be empty.");
  if (cleanTask.length > 4000) throw new Error("Project task exceeds the 4,000-character limit.");
  const targetLines = options.targetLines ?? (options.mode === "long-code" ? TARGET_LONG_CODE_LINES : 1);
  if (!Number.isInteger(targetLines) || targetLines < 1 || targetLines > 100000) {
    throw new Error("Target substantive line count must be between 1 and 100,000.");
  }
  const maxNewTokens = options.maxNewTokens ?? MAX_TOKENS_PER_CHUNK;
  if (!Number.isInteger(maxNewTokens) || maxNewTokens < 1 || maxNewTokens > MAX_TOKENS_PER_CHUNK) {
    throw new Error("Per-chunk token limit must be between 1 and 256.");
  }
  const maxChunks = options.maxChunks ?? DEFAULT_MAX_CHUNKS;
  if (!Number.isSafeInteger(maxChunks) || maxChunks < 1 || maxChunks > MAX_SUPPORTED_CHUNKS) {
    throw new Error("Chunk limit must be between 1 and " + MAX_SUPPORTED_CHUNKS + ".");
  }
  let files = (options.initialFiles ?? []).map(file => ({ ...file }));
  if (files.length) validateProjectFiles(files);
  const maxRepairAttempts = options.maxRepairAttempts ?? 3;
  if (!Number.isInteger(maxRepairAttempts) || maxRepairAttempts < 0 || maxRepairAttempts > 10) {
    throw new Error("Repair attempt limit must be between 0 and 10.");
  }
  let done = false;
  let calls = 0;
  let repairAttempts = 0;
  let repairFeedback = "";
  while (!done && calls < maxChunks) {
    calls++;
    const prompt = buildChunkPrompt(cleanTask, files, targetLines, options.mode, repairFeedback);
    const raw = await generator(prompt, maxNewTokens);
    let chunk: GeneratedChunk;
    try {
      chunk = parseChunk(raw);
    } catch (error) {
      repairAttempts++;
      if (repairAttempts > maxRepairAttempts) {
        throw new Error("Model failed to return valid JSON after " + maxRepairAttempts + " format-repair attempts: " + (error instanceof Error ? error.message : String(error)));
      }
      repairFeedback = "Previous response was rejected because it was not a valid structured chunk: " + (error instanceof Error ? error.message : String(error));
      continue;
    }
    const index = files.findIndex(file => file.path === chunk.path);
    if (chunk.action === "create") {
      if (index >= 0) throw new Error("Model attempted to create an existing file: " + chunk.path);
      files = [...files, { path: chunk.path, content: chunk.content }];
    } else if (chunk.action === "replace") {
      if (index < 0) throw new Error("Model attempted to replace a file that does not exist: " + chunk.path);
      files = files.map((file, fileIndex) => fileIndex === index ? { ...file, content: chunk.content } : file);
    } else {
      if (index < 0) throw new Error("Model attempted to append to a file that does not exist: " + chunk.path);
      files = files.map((file, fileIndex) => fileIndex === index
        ? { ...file, content: file.content + chunk.content }
        : file);
    }
    validateProjectFiles(files);
    const summary = summarize(files);
    done = chunk.done && (options.mode !== "long-code" || summary.lines > 5000);
    if (done && options.validateProject) {
      const validation = await options.validateProject(files);
      if (!validation.passed) {
        repairAttempts++;
        if (repairAttempts > maxRepairAttempts) {
          throw new Error("Project validation failed after " + maxRepairAttempts + " repair attempts: " + validation.feedback);
        }
        repairFeedback = validation.feedback.slice(0, 4000);
        done = false;
      }
    }
    const progress = { calls, files: files.length, substantiveLines: summary.lines, done, repairAttempts };
    options.onProgress?.(progress);
    if (chunk.done && options.mode === "long-code" && summary.lines <= 5000) {
      // A premature done marker is not accepted; ask for another chunk.
      done = false;
    }
  }
  const summary = summarize(files);
  if (!done) {
    throw new Error("Generation did not reach its acceptance target within " + maxChunks + " chunks. Current substantive lines: " + summary.lines + ".");
  }
  if (options.mode === "long-code" && summary.lines <= 5000) {
    throw new Error("Long-code acceptance requires more than 5,000 substantive lines.");
  }
  if (options.mode === "long-code" && summary.repeatedLineRatio > 0.35) {
    throw new Error("Long-code output contains too many repeated lines to count as substantive implementation.");
  }
  if (options.mode === "long-code" && files.some(file => /\b(?:TODO|FIXME|placeholder|not implemented)\b/i.test(file.content))) {
    throw new Error("Long-code output contains unfinished placeholder markers.");
  }
  return {
    files,
    progress: { calls, files: files.length, substantiveLines: summary.lines, done: true, repairAttempts },
    repeatedLineRatio: summary.repeatedLineRatio,
  };
}

export function countSubstantiveCodeLines(files: WorkflowFile[]): number {
  return summarize(files).lines;
}
