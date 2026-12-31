import { describe, expect, it } from "vitest";
import { countSubstantiveCodeLines, generateProjectInChunks } from "./projectGeneration";
import { diagnoseProject } from "./projectDiagnostics";

const json = (value: unknown) => JSON.stringify(value);

describe("Phase 6 structured project generation", () => {
  it("creates multiple connected files through separate bounded model calls", async () => {
    const prompts: string[] = [];
    const chunks = [
      json({ path: "src/app.js", action: "create", content: "export function answer() { return 42; }\\n", done: false }),
      json({ path: "index.html", action: "create", content: '<!doctype html><script type="module" src="./src/app.js"></script>\\n', done: true }),
    ];
    const result = await generateProjectInChunks(
      "Create a two-file web project with a JavaScript module and HTML entry point.",
      async (prompt, tokens) => {
        prompts.push(prompt);
        expect(tokens).toBe(256);
        return chunks.shift()!;
      },
      { mode: "multi-file", maxChunks: 3 },
    );
    expect(result.progress.done).toBe(true);
    expect(result.progress.calls).toBe(2);
    expect(result.files.map(file => file.path)).toEqual(["src/app.js", "index.html"]);
    expect(prompts[1]).toContain("src/app.js");
  });

  it("keeps the complete project manifest visible after many files are created", async () => {
    const initial = Array.from({ length: 12 }, (_, index) => ({
      path: "src/module-" + index + ".js",
      content: "export const module" + index + " = " + index + ";\\n",
    }));
    let observedPrompt = "";
    await generateProjectInChunks(
      "Add one final module at src/final.js while preserving every earlier module.",
      async prompt => {
        observedPrompt = prompt;
        return json({
          path: "src/final.js",
          action: "create",
          content: "export const finalModule = true;\\n",
          done: true,
        });
      },
      { mode: "multi-file", initialFiles: initial },
    );
    expect(observedPrompt).toContain("src/module-0.js");
    expect(observedPrompt).toContain("src/module-11.js");
    expect(observedPrompt).toContain("Add one final module at src/final.js");
    expect(observedPrompt).toContain("Original task (authoritative");
  });

  it("feeds structural validation failures back into a repair call", async () => {
    const prompts: string[] = [];
    const chunks = [
      json({ path: "index.html", action: "create", content: '<!doctype html><script src="app.js"></script>\\n', done: true }),
      json({ path: "app.js", action: "create", content: "console.log('ready');\\n", done: true }),
    ];
    const result = await generateProjectInChunks(
      "Create a two-file web project with a valid script reference.",
      async prompt => { prompts.push(prompt); return chunks.shift()!; },
      {
        mode: "multi-file",
        validateProject: files => {
          const diagnostics = diagnoseProject(files);
          return { passed: files.length >= 2 && diagnostics.length === 0, feedback: diagnostics.map(item => item.message).join("\\n") };
        },
      },
    );
    expect(result.progress.repairAttempts).toBe(1);
    expect(result.progress.calls).toBe(2);
    expect(prompts[1]).toContain("Validation feedback to fix");
    expect(result.files).toHaveLength(2);
  });

  it("repairs an existing broken file with an explicit replace action", async () => {
    const initial = [{ path: "math_ops.py", content: "def add(a, b):\\n    return a - b\\n" }];
    const result = await generateProjectInChunks(
      "Fix math_ops.py so add returns the sum of its arguments.",
      async () => json({
        path: "math_ops.py",
        action: "replace",
        content: "def add(a, b):\\n    return a + b\\n",
        done: true,
      }),
      {
        mode: "multi-file",
        initialFiles: initial,
        validateProject: files => ({
          passed: files.some(file => file.path === "math_ops.py" && file.content.includes("return a + b")),
          feedback: "math_ops.py must return the sum, not the difference.",
        }),
      },
    );
    expect(result.files[0].content).toContain("return a + b");
    expect(result.progress.repairAttempts).toBe(0);
    expect(initial[0].content).toContain("return a - b");
  });

  it("continues long-code output until more than 5,000 substantive lines exist", async () => {
    const first = Array.from({ length: 3000 }, (_, index) => "const value" + index + " = " + index + ";").join("\\n") + "\\n";
    const second = Array.from({ length: 2002 }, (_, index) => "function item" + index + "() { return " + index + "; }").join("\\n") + "\\n";
    const chunks = [
      json({ path: "src/generated.js", action: "create", content: first, done: true }),
      json({ path: "src/generated.js", action: "append", content: second, done: true }),
    ];
    const result = await generateProjectInChunks(
      "Generate a large, substantive JavaScript module with distinct declarations and functions.",
      async () => chunks.shift()!,
      { mode: "long-code", maxChunks: 3 },
    );
    expect(result.progress.substantiveLines).toBe(5002);
    expect(countSubstantiveCodeLines(result.files)).toBeGreaterThan(5000);
    expect(result.files).toHaveLength(1);
  });

  it("validates and repairs long-code output before accepting the 5,000-line target", async () => {
    const prompts: string[] = [];
    const broken = ["const BROKEN = true;", ...Array.from({ length: 5000 }, (_, index) => "const first" + index + " = " + index + ";")].join("\\n");
    const repaired = Array.from({ length: 5001 }, (_, index) => "const repaired" + index + " = " + index + ";").join("\\n");
    const chunks = [
      json({ path: "src/large.js", action: "create", content: broken, done: true }),
      json({ path: "src/large.js", action: "replace", content: repaired, done: true }),
    ];
    const result = await generateProjectInChunks(
      "Generate a long JavaScript module and fix structural validation errors.",
      async prompt => { prompts.push(prompt); return chunks.shift()!; },
      {
        mode: "long-code",
        maxChunks: 3,
        validateProject: files => ({
          passed: files.every(file => !file.content.includes("BROKEN")),
          feedback: "Remove the BROKEN marker from generated source.",
        }),
      },
    );
    expect(result.progress.substantiveLines).toBe(5001);
    expect(result.progress.repairAttempts).toBe(1);
    expect(prompts[1]).toContain("Validation feedback to fix");
    expect(result.files[0].content).not.toContain("BROKEN");
  });

  it("retries a malformed JSON chunk using explicit format feedback", async () => {
    const prompts: string[] = [];
    const chunks = [
      "This is not JSON",
      json({ path: "src/app.js", action: "create", content: "export const ready = true;\\n", done: true }),
    ];
    const result = await generateProjectInChunks(
      "Create a one-file JavaScript module.",
      async prompt => { prompts.push(prompt); return chunks.shift()!; },
      { mode: "multi-file", maxRepairAttempts: 1 },
    );
    expect(result.progress.repairAttempts).toBe(1);
    expect(result.files[0].path).toBe("src/app.js");
    expect(prompts[1]).toContain("Previous response was rejected");
  });

  it("rejects unsafe paths and duplicate create operations", async () => {
    await expect(generateProjectInChunks("Build a project", async () =>
      json({ path: "../escape.js", action: "create", content: "x", done: true }),
    { mode: "multi-file" })).rejects.toThrow("unsafe");

    let call = 0;
    await expect(generateProjectInChunks("Build a project", async () => {
      call++;
      return json({ path: "src/app.js", action: "create", content: "const ok = true;\\n", done: call === 2 });
    }, { mode: "multi-file", maxChunks: 3 })).rejects.toThrow("existing file");
  });

  it("does not accept a long-code done marker below the threshold", async () => {
    await expect(generateProjectInChunks("Write long code", async () =>
      json({ path: "src/app.js", action: "create", content: "const short = true;\\n", done: true }),
    { mode: "long-code", maxChunks: 1 })).rejects.toThrow("did not reach its acceptance target");
  });

  it("rejects repeated filler and unfinished markers in long-code output", async () => {
    const repeated = Array.from({ length: 5002 }, () => "const filler = true;").join("\\n");
    await expect(generateProjectInChunks("Generate a substantial module", async () =>
      json({ path: "src/filler.js", action: "create", content: repeated, done: true }),
    { mode: "long-code", maxChunks: 1 })).rejects.toThrow("repeated lines");

    const unfinished = Array.from({ length: 5001 }, (_, index) => "const value" + index + " = " + index + ";").join("\\n") + "\\n// TODO: finish";
    await expect(generateProjectInChunks("Generate a substantial module", async () =>
      json({ path: "src/unfinished.js", action: "create", content: unfinished, done: true }),
    { mode: "long-code", maxChunks: 1 })).rejects.toThrow("placeholder markers");
  });

  it("rejects malformed model chunks without changing input files", async () => {
    const initial = [{ path: "src/existing.js", content: "export const keep = true;\\n" }];
    await expect(generateProjectInChunks("Modify project", async () => "not json", {
      mode: "multi-file", initialFiles: initial,
    })).rejects.toThrow("valid JSON");
    expect(initial[0].content).toContain("keep");
  });
});
