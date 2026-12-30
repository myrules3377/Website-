import { afterEach, describe, expect, it, vi } from "vitest";
import { getLocalRuntimeStatus, normalizeEngineUrl, runOwnedModel } from "./localEngineClient";

afterEach(() => vi.restoreAllMocks());

describe("local engine client", () => {
  it("normalizes local engine URLs", () => {
    expect(normalizeEngineUrl(" http://127.0.0.1:8000/ ")).toBe("http://127.0.0.1:8000");
    expect(() => normalizeEngineUrl("file:///tmp/engine")).toThrow();
  });

  it("reads owned-model readiness without claiming a model is present", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({
      engine_ready: true, compatible_model_server_connected: false,
      owned_model: { manifest_valid: false, weights_present: false, checkpoint_verified: false, ready: false },
      generation_ready: false,
    }), { status: 200 })));
    const result = await getLocalRuntimeStatus("http://127.0.0.1:8000");
    expect(result.engine_ready).toBe(true);
    expect(result.owned_model.ready).toBe(false);
  });

  it("defaults to deep reasoning and returns reasoning metadata", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      model_name: "Project Model", architecture: "small-causal-transformer-v3",
      reasoning_mode: "deep", reasoning_passes: 0, reasoning_method: "deterministic-local-reasoning-tool",
      tool_verified: true, tool_category: "arithmetic-en", output: "Final answer: hello", warning: "Evaluate first",
    }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    const result = await runOwnedModel("http://127.0.0.1:8000/", "Write hello");
    expect(result.output).toContain("hello");
    expect(result.reasoning_mode).toBe("deep");
    expect(result.reasoning_passes).toBe(0);
    expect(result.reasoning_method).toBe("deterministic-local-reasoning-tool");
    expect(result.tool_verified).toBe(true);
    expect(result.tool_category).toBe("arithmetic-en");
    const request = JSON.parse(String(fetchMock.mock.calls[0]?.[1]?.body));
    expect(request.reasoning_mode).toBe("deep");
  });

  it("allows fast greedy reasoning mode", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      model_name: "Project Model", architecture: "small-causal-transformer-v3",
      reasoning_mode: "fast", reasoning_passes: 1, output: "hello", warning: "Evaluate first",
    }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    const result = await runOwnedModel("http://127.0.0.1:8000", "Write hello", "fast");
    expect(result.reasoning_mode).toBe("fast");
    const options = fetchMock.mock.calls[0][1] as RequestInit;
    const request = JSON.parse(String(options.body));
    expect(request.reasoning_mode).toBe("fast");
  });

  it("surfaces missing-checkpoint errors", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: "No owned-model checkpoint is installed." }), { status: 503 })));
    await expect(runOwnedModel("http://127.0.0.1:8000", "Generate code")).rejects.toThrow("No owned-model checkpoint");
  });
});


describe("owned-model project generation", () => {
  it("returns validated review-only project files", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({
      project_name: "Demo", summary: "Generated", files: [{ path: "README.md", content: "# Demo" }],
      file_count: 1, total_bytes: 6, model_name: "MY OWN", checkpoint_sha256: "a".repeat(64),
      saved: false, executed: false, warning: "Review before use",
    }), { status: 200 })));
    const { generateOwnedModelProject } = await import("./localEngineClient");
    const result = await generateOwnedModelProject("http://127.0.0.1:8000", {
      prompt: "Create a small demo", project_name: "Demo", target: "web", mode: "create", existing_files: [],
    });
    expect(result.files[0].path).toBe("README.md");
    expect(result.executed).toBe(false);
  });

  it("rejects a response that claims automatic execution or saving", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({
      files: [{ path: "main.py", content: "print(1)" }], saved: true, executed: true,
    }), { status: 200 })));
    const { generateOwnedModelProject } = await import("./localEngineClient");
    await expect(generateOwnedModelProject("http://127.0.0.1:8000", {
      prompt: "Create a small demo", project_name: "Demo", target: "python", mode: "create", existing_files: [],
    })).rejects.toThrow("invalid or unsafe");
  });
});
