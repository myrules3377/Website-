import { describe, expect, it } from "vitest";
import { baselineCapabilities, getModelConnectionState, resolveCapabilities, type ModelManifest } from "./capabilityRegistry";

const goodManifest: ModelManifest = {
  modelName: "MY OWN Coding Model", version: "0.2.0",
  checkpointLoaded: true, checkpointHashVerified: true, benchmarkStatus: "passed",
  capabilities: [{ id: "web", benchmarkPassed: true }, { id: "android", benchmarkPassed: false }],
};

describe("truthful model capability registry", () => {
  it("marks shipped cross-platform generators as starter, not unavailable or verified", () => {
    for (const id of ["web", "android", "flutter", "ios", "desktop", "games", "backend", "database", "debugging"] as const) {
      expect(baselineCapabilities.find(item => item.id === id)?.level).toBe("starter");
    }
    expect(baselineCapabilities.find(item => item.id === "project-editing")?.level).toBe("unavailable");
    expect(baselineCapabilities.find(item => item.id === "testing")?.level).toBe("unavailable");
  });
  it("does not trust capability claims without a loaded, verified, benchmarked checkpoint", () => {
    expect(getModelConnectionState(null)).toBe("not-connected");
    expect(resolveCapabilities({ ...goodManifest, checkpointHashVerified: false }).find(item => item.id === "web")?.level).toBe("starter");
    expect(resolveCapabilities({ ...goodManifest, benchmarkStatus: "failed" }).find(item => item.id === "web")?.level).toBe("starter");
  });
  it("promotes only individually benchmarked capabilities", () => {
    const result = resolveCapabilities(goodManifest);
    expect(getModelConnectionState(goodManifest)).toBe("verified");
    expect(result.find(item => item.id === "web")?.level).toBe("verified");
    expect(result.find(item => item.id === "android")?.level).toBe("starter");
    expect(result.find(item => item.id === "games")?.level).toBe("starter");
    expect(result.find(item => item.id === "project-editing")?.level).toBe("unavailable");
  });
});
