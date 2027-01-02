import { describe, expect, it } from "vitest";
import {
  assertNonEmptyModelOutput,
  buildOwnModelTaskPrompt,
  createOwnModelOutputFile,
  isSafeProjectPath,
  validateProjectFiles,
} from "./ownModelWorkflow";

describe("own-model project workflow", () => {
  it("builds a prompt with the active file context and user task last", () => {
    const prompt = buildOwnModelTaskPrompt({
      task: "Fix this function",
      projectName: "Demo",
      mode: "modify",
      activePath: "src/app.js",
      files: [{ path: "src/app.js", content: "function add(a,b) { return a-b; }" }],
    });
    expect(prompt).toContain("Active file: src/app.js");
    expect(prompt).toContain("Current file excerpt:");
    expect(prompt.endsWith("User task: Fix this function\nReturn a concise draft only. Do not claim tests ran.")).toBe(true);
  });

  it("rejects an empty or oversized task", () => {
    const base = { projectName: "Demo", mode: "create" as const, files: [], activePath: "" };
    expect(() => buildOwnModelTaskPrompt({ ...base, task: "  " })).toThrow("Write a task");
    expect(() => buildOwnModelTaskPrompt({ ...base, task: "x".repeat(4001) })).toThrow("4,000");
  });

  it("rejects unsafe, duplicate, oversized and excessive project files", () => {
    expect(isSafeProjectPath("../secret.txt")).toBe(false);
    expect(isSafeProjectPath("/root.txt")).toBe(false);
    expect(isSafeProjectPath("src\\secret.txt")).toBe(false);
    expect(validateProjectFiles([{ path: "src/a.js", content: "ok" }]).fileCount).toBe(1);
    expect(() => validateProjectFiles([{ path: "a.js", content: "" }, { path: "a.js", content: "" }])).toThrow("Duplicate");
    expect(() => validateProjectFiles([{ path: "a.js", content: "x".repeat(2 * 1024 * 1024 + 1) }])).toThrow("2 MB");
    expect(() => validateProjectFiles(Array.from({ length: 201 }, (_, i) => ({ path: i + ".txt", content: "" })))).toThrow("200-file");
  });

  it("rejects EOS-only and whitespace-only model output instead of saving a false success", () => {
    expect(() => assertNonEmptyModelOutput("", 0)).toThrow("no text was produced");
    expect(() => assertNonEmptyModelOutput("   ", 2)).toThrow("no text was produced");
    expect(() => assertNonEmptyModelOutput("x", 1)).toThrow("kam az kam 8 tokens");
    expect(assertNonEmptyModelOutput("  const answer = 42;  ", 8)).toBe("const answer = 42;");
  });

  it("creates a separate reviewable output file without replacing source files", () => {
    expect(createOwnModelOutputFile("draft").path).toBe("model-output.md");
    expect(createOwnModelOutputFile("draft").content).toContain("review before applying");
  });
});
