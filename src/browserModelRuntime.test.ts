import { describe, expect, it } from "vitest";
import { strToU8, zipSync } from "fflate";
import { generateWithBrowserModel, loadBrowserModel } from "./browserModelRuntime";

async function digest(bytes: Uint8Array): Promise<string> {
  const value = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(value), item => item.toString(16).padStart(2, "0")).join("");
}

async function fixtureFile(options: { corruptHash?: boolean; architecture?: string; eosFirst?: boolean } = {}): Promise<Blob & { name: string }> {
  const config = { vocab_size: 259, context_length: 16, width: 8, layers: 1, heads: 2, kv_heads: 1,
    dropout: 0, position_encoding: "rope", normalization: "rms_norm", feed_forward_type: "swiglu", architecture: "small-causal-transformer-v3-rope-gqa-rmsnorm-swiglu",
    embedding_weights_tied: true };
  const shapes: Record<string, number[]> = {
    "token_embedding.weight": [259, 8], "final_norm.weight": [8],
    "blocks.0.norm1.weight": [8], "blocks.0.norm2.weight": [8],
    "blocks.0.attention.qkv.weight": [16, 8], "blocks.0.attention.output.weight": [8, 8],
    "blocks.0.feed_forward.gate_proj.weight": [24, 8], "blocks.0.feed_forward.up_proj.weight": [24, 8],
    "blocks.0.feed_forward.down_proj.weight": [8, 24],
  };
  const chunks: Uint8Array[] = [];
  const tensors: Record<string, { shape: number[]; offset: number; length: number }> = {};
  let offset = 0;
  for (const [name, shape] of Object.entries(shapes)) {
    const values = new Float32Array(shape.reduce((a, b) => a * b, 1));
    if (name === "token_embedding.weight" && !options.eosFirst) values[68 * 8] = 1; // ASCII 'A' token wins greedy decoding.
    if (name.endsWith("norm1.weight") || name.endsWith("norm2.weight") || name === "final_norm.weight") values.fill(1);
    const bytes = new Uint8Array(values.length * 4);
    const view = new DataView(bytes.buffer);
    values.forEach((value, index) => view.setFloat32(index * 4, value, true));
    tensors[name] = { shape, offset, length: bytes.length };
    chunks.push(bytes); offset += bytes.length;
  }
  const weights = new Uint8Array(offset);
  let cursor = 0;
  for (const chunk of chunks) { weights.set(chunk, cursor); cursor += chunk.length; }
  const weightsHash = await digest(weights);
  const manifest = {
    format: "my-own-vip-browser-model", format_version: 1, model_name: "Browser runtime test model",
    architecture: options.architecture || "small-causal-transformer-v3-rope-gqa-rmsnorm-swiglu",
    model_config: config,
    tokenizer: { type: "byte-bpe-v1", vocab_size: 259, pad_id: 0, bos_id: 1, eos_id: 2, merges: [] },
    training_origin: "random_initialization", weights_file: "weights.bin", weights_sha256: options.corruptHash ? "0".repeat(64) : weightsHash,
    weights_bytes: weights.length, tensors, aliases: { "lm_head.weight": "token_embedding.weight" },
    limits: { context_length: 16, max_new_tokens_per_request: 256 },
  };
  const archive = zipSync({ "model-manifest.json": strToU8(JSON.stringify(manifest)), "weights.bin": weights });
  const blob = new Blob([archive as BlobPart]) as Blob & { name: string };
  Object.defineProperty(blob, "name", { value: "test-model.zip" });
  return blob;
}

describe("offline own-model browser runtime", () => {
  it("loads a hash-verified package and performs greedy token generation", async () => {
    const model = await loadBrowserModel(await fixtureFile());
    const result = await generateWithBrowserModel(model, "A", 3);
    expect(result.text).toBe("AAA");
    expect(result.generatedTokens).toBe(3);
    expect(result.elapsedMs).toBeGreaterThanOrEqual(0);
  });

  it("reports immediate EOS clearly instead of treating an empty draft as success", async () => {
    const model = await loadBrowserModel(await fixtureFile({ eosFirst: true }));
    const result = await generateWithBrowserModel(model, "A", 32);
    expect(result.text).toBe("");
    expect(result.generatedTokens).toBe(0);
    expect(result.stopReason).toBe("eos");
  });

  it("rejects weights whose SHA-256 does not match the package manifest", async () => {
    await expect(loadBrowserModel(await fixtureFile({ corruptHash: true }))).rejects.toThrow("SHA-256");
  });

  it("rejects model architectures without a verified adapter", async () => {
    await expect(loadBrowserModel(await fixtureFile({ architecture: "unknown-transformer" }))).rejects.toThrow("supports only");
  });

  it("enforces prompt and generation bounds", async () => {
    const model = await loadBrowserModel(await fixtureFile());
    await expect(generateWithBrowserModel(model, "  ", 2)).rejects.toThrow("Prompt cannot be empty");
    await expect(generateWithBrowserModel(model, "A", 257)).rejects.toThrow("between 1 and 256");
  });
});
