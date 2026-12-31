import { existsSync, readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { generateWithBrowserModel, loadBrowserModel } from "./browserModelRuntime";

const modelPackagePath = "public/models/own-model.zip";
const hasSelectedModelPackage = existsSync(modelPackagePath);

describe.skipIf(!hasSelectedModelPackage)("actual selected offline browser model package", () => {
  it("loads the selected model and generates tokens without a network API", async () => {
    const bytes = new Uint8Array(readFileSync(modelPackagePath));
    const blob = new Blob([bytes as unknown as BlobPart]) as Blob & { name: string };
    Object.defineProperty(blob, "name", { value: "own-model.zip" });

    const model = await loadBrowserModel(blob);
    const result = await generateWithBrowserModel(
      model,
      "Write a Python function named add(a, b) that returns a + b.",
      32,
    );

    expect(result.generatedTokens).toBeGreaterThan(0);
    expect(result.generatedTokens).toBeLessThanOrEqual(32);
    expect(result.text.trim().length).toBeGreaterThan(0);
    expect(["eos", "max_tokens"]).toContain(result.stopReason);
  });
});
