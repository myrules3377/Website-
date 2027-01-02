import { strFromU8, unzipSync } from "fflate";

export type BrowserModel = {
  manifest: ModelManifest;
  tensors: Map<string, Float32Array>;
};

type TensorDescriptor = { shape: number[]; offset: number; length: number };
type ModelManifest = {
  format: string;
  format_version: number;
  model_name: string;
  architecture: string;
  model_config: {
    vocab_size: number; context_length: number; width: number; layers: number;
    heads: number; kv_heads: number; dropout: number; architecture: string; position_encoding: string;
    normalization: string; feed_forward_type: string; embedding_weights_tied: boolean;
  };
  tokenizer: { type: string; vocab_size: number; pad_id: number; bos_id: number; eos_id: number; merges: number[][] };
  training_origin: string;
  weights_file: string;
  weights_sha256: string;
  weights_bytes: number;
  tensors: Record<string, TensorDescriptor>;
  aliases: Record<string, string>;
  limits: { context_length: number; max_new_tokens_per_request: number };
};

const ARCH = "small-causal-transformer-v3-rope-gqa-rmsnorm-swiglu";
const MAX_PACKAGE_BYTES = 64 * 1024 * 1024;

function assert(condition: unknown, message: string): asserts condition {
  if (!condition) throw new Error(message);
}
function product(values: number[]): number {
  return values.reduce((a, b) => a * b, 1);
}
async function sha256(bytes: Uint8Array): Promise<string> {
  assert(globalThis.crypto?.subtle, "Secure browser crypto is required to verify the model package.");
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest), value => value.toString(16).padStart(2, "0")).join("");
}

function validateZipEnvelope(bytes: Uint8Array): void {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const min = Math.max(0, bytes.length - 65557);
  let eocd = -1;
  for (let i = bytes.length - 22; i >= min; i--) {
    if (view.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
  }
  assert(eocd >= 0, "Invalid ZIP: end-of-central-directory record is missing.");
  const disk = view.getUint16(eocd + 4, true);
  const centralDisk = view.getUint16(eocd + 6, true);
  const entries = view.getUint16(eocd + 10, true);
  const centralSize = view.getUint32(eocd + 12, true);
  const centralOffset = view.getUint32(eocd + 16, true);
  assert(disk === 0 && centralDisk === 0 && entries === 2, "ZIP must contain exactly two files on one disk.");
  assert(centralOffset + centralSize <= eocd, "ZIP central directory is out of bounds.");
  let cursor = centralOffset;
  const names = new Set<string>();
  let totalUncompressed = 0;
  for (let index = 0; index < entries; index++) {
    assert(cursor + 46 <= eocd && view.getUint32(cursor, true) === 0x02014b50, "Invalid ZIP central directory entry.");
    const flags = view.getUint16(cursor + 8, true);
    const method = view.getUint16(cursor + 10, true);
    const compressed = view.getUint32(cursor + 20, true);
    const uncompressed = view.getUint32(cursor + 24, true);
    const nameLength = view.getUint16(cursor + 28, true);
    const extraLength = view.getUint16(cursor + 30, true);
    const commentLength = view.getUint16(cursor + 32, true);
    const nameStart = cursor + 46;
    const nameEnd = nameStart + nameLength;
    assert(nameEnd + extraLength + commentLength <= eocd, "ZIP entry metadata is out of bounds.");
    const name = new TextDecoder().decode(bytes.subarray(nameStart, nameEnd));
    assert((flags & 1) === 0 && (method === 0 || method === 8), "Encrypted or unsupported ZIP compression is not allowed.");
    assert(name === "model-manifest.json" || name === "weights.bin", "Unexpected file in model ZIP.");
    assert(!names.has(name), "Duplicate file in model ZIP.");
    assert(uncompressed <= MAX_PACKAGE_BYTES && compressed <= MAX_PACKAGE_BYTES, "ZIP entry exceeds the supported size limit.");
    totalUncompressed += uncompressed;
    assert(totalUncompressed <= MAX_PACKAGE_BYTES, "Uncompressed model ZIP exceeds the 64 MB safety limit.");
    names.add(name);
    cursor = nameEnd + extraLength + commentLength;
  }
  assert(cursor === centralOffset + centralSize, "ZIP central directory size is inconsistent.");
  assert(names.has("model-manifest.json") && names.has("weights.bin"), "ZIP is missing required model files.");
}

export async function loadBrowserModel(file: Blob & { name: string }): Promise<BrowserModel> {
  assert(file.size > 0 && file.size <= MAX_PACKAGE_BYTES, "Model ZIP must be between 1 byte and 64 MB.");
  assert(file.name.toLowerCase().endsWith(".zip"), "Select the model package ZIP exported by this project.");
  const archiveBytes = new Uint8Array(await file.arrayBuffer());
  validateZipEnvelope(archiveBytes);
  const archive = unzipSync(archiveBytes);
  const manifestBytes = archive["model-manifest.json"];
  const weights = archive["weights.bin"];
  assert(manifestBytes && weights, "ZIP must contain model-manifest.json and weights.bin.");
  assert(weights.byteLength <= MAX_PACKAGE_BYTES, "Model weights exceed the supported package limit.");
  const manifest = JSON.parse(strFromU8(manifestBytes)) as ModelManifest;
  assert(manifest.format === "my-own-vip-browser-model" && manifest.format_version === 1, "Unsupported model package format.");
  assert(manifest.architecture === ARCH, "This browser runtime supports only the verified V3 RoPE/GQA/RMSNorm/SwiGLU architecture.");
  const c = manifest.model_config;
  assert(c && c.architecture === manifest.architecture && c.position_encoding === "rope" && c.normalization === "rms_norm" && c.feed_forward_type === "swiglu" && c.embedding_weights_tied === true, "Unsupported model configuration.");
  assert(Number.isInteger(c.vocab_size) && c.vocab_size >= 259 && c.vocab_size <= 8192, "Invalid vocabulary size.");
  assert(Number.isInteger(c.context_length) && c.context_length >= 8 && c.context_length <= 2048, "Invalid context length.");
  assert(Number.isInteger(c.width) && c.width > 0 && c.width <= 1024 && Number.isInteger(c.layers) && c.layers > 0 && c.layers <= 16, "Invalid model dimensions.");
  assert(Number.isInteger(c.heads) && Number.isInteger(c.kv_heads) && c.width % c.heads === 0 && c.heads % c.kv_heads === 0, "Invalid attention dimensions.");
  assert((c.width / c.heads) % 2 === 0, "RoPE head dimension must be even.");
  assert(manifest.tokenizer?.type === "byte-bpe-v1" && manifest.tokenizer.vocab_size === c.vocab_size, "Tokenizer does not match model vocabulary.");
  assert(Array.isArray(manifest.tokenizer.merges) && manifest.tokenizer.merges.length === c.vocab_size - 259, "Tokenizer merge table size is invalid.");
  const availableTokens = new Set(Array.from({ length: 256 }, (_, index) => index + 3));
  manifest.tokenizer.merges.forEach((pair, index) => {
    assert(Array.isArray(pair) && pair.length === 2 && pair.every(Number.isInteger), "Invalid tokenizer merge record.");
    assert(availableTokens.has(pair[0]) && availableTokens.has(pair[1]), "Tokenizer merge references an unknown token.");
    availableTokens.add(259 + index);
  });
  assert(manifest.training_origin === "random_initialization", "Unrecognized checkpoint training origin.");
  assert(manifest.weights_bytes === weights.byteLength, "Weights size does not match manifest.");
  assert(await sha256(weights) === manifest.weights_sha256, "Weights SHA-256 verification failed.");
  const tensors = new Map<string, Float32Array>();
  const ranges: Array<[number, number]> = [];
  const view = new DataView(weights.buffer, weights.byteOffset, weights.byteLength);
  for (const [name, descriptor] of Object.entries(manifest.tensors)) {
    assert(Array.isArray(descriptor.shape) && descriptor.shape.length >= 1 && descriptor.shape.length <= 2, "Invalid tensor shape: " + name);
    assert(descriptor.shape.every(d => Number.isInteger(d) && d > 0), "Invalid tensor dimension: " + name);
    const expectedLength = product(descriptor.shape) * 4;
    assert(Number.isSafeInteger(expectedLength) && descriptor.length === expectedLength, "Invalid tensor byte length: " + name);
    assert(Number.isSafeInteger(descriptor.offset) && descriptor.offset >= 0 && descriptor.offset + expectedLength <= weights.byteLength, "Tensor is outside weights file: " + name);
    ranges.push([descriptor.offset, descriptor.offset + expectedLength]);
    const values = new Float32Array(expectedLength / 4);
    for (let i = 0; i < values.length; i++) {
      const value = view.getFloat32(descriptor.offset + i * 4, true);
      assert(Number.isFinite(value), "Non-finite model weight: " + name);
      values[i] = value;
    }
    tensors.set(name, values);
  }
  ranges.sort((a, b) => a[0] - b[0]);
  for (let i = 1; i < ranges.length; i++) assert(ranges[i - 1][1] <= ranges[i][0], "Overlapping tensor ranges in model package.");
  assert(manifest.aliases?.["lm_head.weight"] === "token_embedding.weight", "Tied output embedding alias is missing.");
  const required = ["token_embedding.weight", "final_norm.weight"];
  for (let layer = 0; layer < c.layers; layer++) {
    const prefix = "blocks." + layer + ".";
    required.push(prefix + "norm1.weight", prefix + "norm2.weight", prefix + "attention.qkv.weight", prefix + "attention.output.weight",
      prefix + "feed_forward.gate_proj.weight", prefix + "feed_forward.up_proj.weight", prefix + "feed_forward.down_proj.weight");
  }
  for (const key of required) assert(tensors.has(key), "Required model tensor is missing: " + key);
  const expectedShapes: Record<string, number[]> = {
    "token_embedding.weight": [c.vocab_size, c.width], "final_norm.weight": [c.width],
  };
  const headDim = c.width / c.heads, kvWidth = c.kv_heads * headDim;
  const hidden = Math.ceil((8 * c.width / 3) / 8) * 8;
  for (let layer = 0; layer < c.layers; layer++) {
    const p = "blocks." + layer + ".";
    expectedShapes[p + "norm1.weight"] = [c.width]; expectedShapes[p + "norm2.weight"] = [c.width];
    expectedShapes[p + "attention.qkv.weight"] = [c.width + 2 * kvWidth, c.width];
    expectedShapes[p + "attention.output.weight"] = [c.width, c.width];
    expectedShapes[p + "feed_forward.gate_proj.weight"] = [hidden, c.width];
    expectedShapes[p + "feed_forward.up_proj.weight"] = [hidden, c.width];
    expectedShapes[p + "feed_forward.down_proj.weight"] = [c.width, hidden];
  }
  for (const [name, shape] of Object.entries(expectedShapes)) {
    assert(JSON.stringify(manifest.tensors[name]?.shape) === JSON.stringify(shape), "Tensor shape does not match architecture: " + name);
  }
  assert(ranges.length === Object.keys(manifest.tensors).length && ranges[0]?.[0] === 0 && ranges[ranges.length - 1]?.[1] === weights.byteLength, "Tensor byte ranges do not cover the weights file.");
  for (let i = 1; i < ranges.length; i++) assert(ranges[i - 1][1] === ranges[i][0], "Unexpected gap in tensor byte ranges.");
  return { manifest, tensors };
}

function linear(input: Float32Array, weight: Float32Array, outputSize: number, inputSize: number): Float32Array {
  const output = new Float32Array(outputSize);
  for (let o = 0; o < outputSize; o++) {
    let sum = 0;
    const base = o * inputSize;
    for (let i = 0; i < inputSize; i++) sum += weight[base + i] * input[i];
    output[o] = sum;
  }
  return output;
}
function rmsNorm(input: Float32Array, weight: Float32Array): Float32Array {
  let square = 0;
  for (let i = 0; i < input.length; i++) square += input[i] * input[i];
  const scale = 1 / Math.sqrt(square / input.length + 1e-6);
  const result = new Float32Array(input.length);
  for (let i = 0; i < input.length; i++) result[i] = input[i] * scale * weight[i];
  return result;
}
function rotate(vector: Float32Array, position: number): void {
  const half = vector.length / 2;
  for (let i = 0; i < half; i++) {
    const inv = 1 / Math.pow(10000, (2 * i) / vector.length);
    const angle = position * inv;
    const cos = Math.cos(angle), sin = Math.sin(angle);
    const a = vector[i * 2], b = vector[i * 2 + 1];
    vector[i * 2] = a * cos - b * sin;
    vector[i * 2 + 1] = a * sin + b * cos;
  }
}
function silu(value: number): number { return value / (1 + Math.exp(-value)); }

function forward(model: BrowserModel, tokenIds: number[]): Float32Array {
  const { model_config: c } = model.manifest;
  const get = (key: string) => {
    const value = model.tensors.get(key);
    assert(value, "Model tensor unavailable: " + key);
    return value;
  };
  const width = c.width, heads = c.heads, kvHeads = c.kv_heads, headDim = width / heads;
  const kvWidth = kvHeads * headDim;
  const hidden = Math.ceil((8 * width / 3) / 8) * 8;
  const embedding = get("token_embedding.weight");
  const sequence: Float32Array[] = tokenIds.map(id => embedding.slice(id * width, (id + 1) * width));
  for (let layer = 0; layer < c.layers; layer++) {
    const prefix = "blocks." + layer + ".";
    const qWeight = get(prefix + "attention.qkv.weight");
    const outWeight = get(prefix + "attention.output.weight");
    const norm1 = get(prefix + "norm1.weight");
    const norm2 = get(prefix + "norm2.weight");
    const gateWeight = get(prefix + "feed_forward.gate_proj.weight");
    const upWeight = get(prefix + "feed_forward.up_proj.weight");
    const downWeight = get(prefix + "feed_forward.down_proj.weight");
    const qRows: Float32Array[] = [], kRows: Float32Array[] = [], vRows: Float32Array[] = [];
    for (let pos = 0; pos < sequence.length; pos++) {
      const qkv = linear(rmsNorm(sequence[pos], norm1), qWeight, width + 2 * kvWidth, width);
      const q = qkv.slice(0, width), k = qkv.slice(width, width + kvWidth), v = qkv.slice(width + kvWidth);
      for (let h = 0; h < heads; h++) rotate(q.subarray(h * headDim, (h + 1) * headDim), pos);
      for (let h = 0; h < kvHeads; h++) rotate(k.subarray(h * headDim, (h + 1) * headDim), pos);
      qRows.push(q); kRows.push(k); vRows.push(v);
    }
    for (let pos = 0; pos < sequence.length; pos++) {
      const attended = new Float32Array(width);
      for (let h = 0; h < heads; h++) {
        const kvh = Math.floor(h / (heads / kvHeads));
        const qStart = h * headDim, kvStart = kvh * headDim;
        const scores = new Float32Array(pos + 1);
        let maxScore = -Infinity;
        for (let t = 0; t <= pos; t++) {
          let score = 0;
          for (let d = 0; d < headDim; d++) score += qRows[pos][qStart + d] * kRows[t][kvStart + d];
          scores[t] = score / Math.sqrt(headDim);
          if (scores[t] > maxScore) maxScore = scores[t];
        }
        let denom = 0;
        for (let t = 0; t <= pos; t++) { scores[t] = Math.exp(scores[t] - maxScore); denom += scores[t]; }
        for (let t = 0; t <= pos; t++) {
          const probability = scores[t] / denom;
          for (let d = 0; d < headDim; d++) attended[qStart + d] += probability * vRows[t][kvStart + d];
        }
      }
      const projected = linear(attended, outWeight, width, width);
      for (let i = 0; i < width; i++) sequence[pos][i] += projected[i];
      const normalized = rmsNorm(sequence[pos], norm2);
      const gate = linear(normalized, gateWeight, hidden, width);
      const up = linear(normalized, upWeight, hidden, width);
      for (let i = 0; i < hidden; i++) gate[i] = silu(gate[i]) * up[i];
      const down = linear(gate, downWeight, width, hidden);
      for (let i = 0; i < width; i++) sequence[pos][i] += down[i];
    }
  }
  const final = rmsNorm(sequence[sequence.length - 1], get("final_norm.weight"));
  const logits = new Float32Array(c.vocab_size);
  for (let token = 0; token < c.vocab_size; token++) {
    let score = 0, base = token * width;
    for (let i = 0; i < width; i++) score += embedding[base + i] * final[i];
    logits[token] = score;
  }
  return logits;
}

function encode(text: string, tokenizer: ModelManifest["tokenizer"]): number[] {
  let tokens = Array.from(new TextEncoder().encode(text), value => value + 3);
  tokenizer.merges.forEach((pair, index) => {
    const mergedId = 259 + index;
    const next: number[] = [];
    for (let i = 0; i < tokens.length;) {
      if (i + 1 < tokens.length && tokens[i] === pair[0] && tokens[i + 1] === pair[1]) {
        next.push(mergedId); i += 2;
      } else { next.push(tokens[i]); i++; }
    }
    tokens = next;
  });
  return [tokenizer.bos_id, ...tokens];
}
function decode(ids: number[], tokenizer: ModelManifest["tokenizer"]): string {
  const vocab = new Map<number, number[]>();
  for (let i = 0; i < 256; i++) vocab.set(i + 3, [i]);
  tokenizer.merges.forEach(([left, right], index) => vocab.set(259 + index, [...(vocab.get(left) || []), ...(vocab.get(right) || [])]));
  const bytes: number[] = [];
  for (const id of ids) {
    if (id === tokenizer.pad_id || id === tokenizer.bos_id || id === tokenizer.eos_id) continue;
    const expanded = vocab.get(id);
    if (expanded) bytes.push(...expanded);
  }
  return new TextDecoder().decode(new Uint8Array(bytes));
}

export async function generateWithBrowserModel(
  model: BrowserModel, prompt: string, maxNewTokens = 32,
  onProgress?: (generated: number, partialText: string) => void,
): Promise<{ text: string; generatedTokens: number; elapsedMs: number; tokensPerSecond: number }> {
  assert(prompt.trim().length > 0, "Prompt cannot be empty.");
  assert(Number.isInteger(maxNewTokens) && maxNewTokens >= 1 && maxNewTokens <= 64, "Generation limit must be between 1 and 64 tokens.");
  const tokenizer = model.manifest.tokenizer;
  const context = model.manifest.model_config.context_length;
  let ids = encode(prompt, tokenizer);
  if (ids.length > context) ids = [tokenizer.bos_id, ...ids.slice(-(context - 1))];
  const generated: number[] = [];
  const started = performance.now();
  for (let i = 0; i < maxNewTokens; i++) {
    const logits = forward(model, ids.slice(-context));
    logits[tokenizer.pad_id] = -Infinity;
    logits[tokenizer.bos_id] = -Infinity;
    let next = 0, best = -Infinity;
    for (let token = 0; token < logits.length; token++) {
      if (logits[token] > best) { best = logits[token]; next = token; }
    }
    if (next === tokenizer.eos_id) break;
    generated.push(next);
    ids.push(next);
    onProgress?.(generated.length, decode(generated, tokenizer));
    await new Promise<void>(resolve => setTimeout(resolve, 0));
  }
  const elapsedMs = performance.now() - started;
  const text = decode(generated, tokenizer);
  if (generated.length === 0 || !text.trim()) {
    throw new Error("Model stopped immediately with EOS and produced no text. This checkpoint is loadable, but its generation quality is not verified.");
  }
  return {
    text,
    generatedTokens: generated.length,
    elapsedMs: Math.round(elapsedMs),
    tokensPerSecond: elapsedMs > 0 ? Math.round(generated.length / (elapsedMs / 1000) * 100) / 100 : 0,
  };
}
