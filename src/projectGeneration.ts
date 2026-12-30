import { isSafeProjectPath, validateProjectFiles, type WorkflowFile } from "./ownModelWorkflow";

export type GeneratedChunk = {
  path: string;
  content: string;
  action: "create" | "append";
  done: boolean;
};
export type GenerationProgress = {
  calls: number;
  files: number;
  substantiveLines: number;
  done: boolean;
};
export type GenerationResult = {
  files: WorkflowFile[];
  progress: GenerationProgress;
  repeatedLineRatio: number;
};
export type ChunkGenerator = (prompt: string, maxNewTokens: number) => Promise<string>;

const MAX_CHUNKS = 512;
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
  if (item.action !== "create" && item.action !== "append") {
    throw new Error("Model chunk action must be create or append.");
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

function buildChunkPrompt(task: string, files: WorkflowFile[], targetLines: number, mode: "multi-file" | "long-code"): string {
  const summary = summarize(files);
  const manifest = files.map(file => file.path + " (" + substantiveLines(file.content).length + " substantive lines)").join("\n");
  return [
    "You are generating a real software project. Return exactly one JSON object and no Markdown fences.",
    'Schema: {"path":"safe/relative/path.ext","action":"create"|"append","content":"source text","done":false}.',
    "Use action=create for a new file and action=append only to continue an existing file.",
    "Never repeat previous content. Do not use filler, placeholder functions, TODOs, or claims that tests passed.",
    "Keep imports, exports, file paths and APIs consistent across the project.",
    "Mode: " + mode,
    "Target substantive lines: " + targetLines,
    "Current substantive lines: " + summary.lines,
    "Remaining substantive lines: " + Math.max(0, targetLines - summary.lines),
    "Existing files:\n" + (manifest || "(none)"),
    "Original task: " + task,
    "Generate the next useful file or continuation chunk. Set done=true only when the requested work is complete."
  ].join("\n\n");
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
  const maxChunks = options.maxChunks ?? MAX_CHUNKS;
  if (!Number.isInteger(maxChunks) || maxChunks < 1 || maxChunks > MAX_CHUNKS) {
    throw new Error("Chunk limit must be between 1 and 512.");
  }
  let files = (options.initialFiles ?? []).map(file => ({ ...file }));
  if (files.length) validateProjectFiles(files);
  let done = false;
  let calls = 0;
  while (!done && calls < maxChunks) {
    calls++;
    const prompt = buildChunkPrompt(cleanTask, files, targetLines, options.mode);
    const raw = await generator(prompt, maxNewTokens);
    const chunk = parseChunk(raw);
    const index = files.findIndex(file => file.path === chunk.path);
    if (chunk.action === "create") {
      if (index >= 0) throw new Error("Model attempted to create an existing file: " + chunk.path);
      files = [...files, { path: chunk.path, content: chunk.content }];
    } else {
      if (index < 0) throw new Error("Model attempted to append to a file that does not exist: " + chunk.path);
      files = files.map((file, fileIndex) => fileIndex === index
        ? { ...file, content: file.content + chunk.content }
        : file);
    }
    validateProjectFiles(files);
    const summary = summarize(files);
    done = chunk.done && (options.mode !== "long-code" || summary.lines > 5000);
    const progress = { calls, files: files.length, substantiveLines: summary.lines, done };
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
    progress: { calls, files: files.length, substantiveLines: summary.lines, done: true },
    repeatedLineRatio: summary.repeatedLineRatio,
  };
}

export function countSubstantiveCodeLines(files: WorkflowFile[]): number {
  return summarize(files).lines;
}
