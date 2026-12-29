export type CapabilityLevel = "unavailable" | "starter" | "verified";
export type CapabilityId =
  | "web" | "android" | "flutter" | "ios" | "desktop" | "games"
  | "backend" | "database" | "debugging" | "project-editing" | "testing";

export type Capability = {
  id: CapabilityId;
  label: string;
  level: CapabilityLevel;
  evidence: string;
};

export type ModelManifest = {
  modelName: string;
  version: string;
  checkpointLoaded: boolean;
  checkpointHashVerified: boolean;
  benchmarkStatus: "not-run" | "failed" | "passed";
  capabilities: Array<{ id: CapabilityId; benchmarkPassed: boolean }>;
};

/** Baseline reflects code that exists in this repository today, not planned features. */
export const baselineCapabilities: Capability[] = [
  { id: "web", label: "Web project scaffolding", level: "starter", evidence: "Generic HTML/CSS/JavaScript scaffold" },
  { id: "android", label: "Android project scaffolding", level: "starter", evidence: "Kotlin, Compose and Media3 starter files" },
  { id: "flutter", label: "Flutter / iOS", level: "unavailable", evidence: "No generator or build verification" },
  { id: "ios", label: "Native iOS", level: "unavailable", evidence: "No generator or build verification" },
  { id: "desktop", label: "Desktop apps", level: "unavailable", evidence: "No desktop generator or build verification" },
  { id: "games", label: "Game projects", level: "unavailable", evidence: "No game engine generator or runtime tests" },
  { id: "backend", label: "Backend services", level: "unavailable", evidence: "No complete backend project generator" },
  { id: "database", label: "Database projects", level: "unavailable", evidence: "No schema migration or database test workflow" },
  { id: "debugging", label: "Automated debugging", level: "unavailable", evidence: "Current checks are basic static file audits" },
  { id: "project-editing", label: "Prompt-based project editing", level: "unavailable", evidence: "Modify mode currently requires manual editing" },
  { id: "testing", label: "Build and runtime testing", level: "unavailable", evidence: "No in-browser compiler or runtime test harness" },
];

/**
 * Model claims are never trusted by themselves. A capability becomes verified
 * only when a checkpoint is loaded, its hash is verified, the model benchmark
 * passes, and that capability has its own passing benchmark.
 */
export function resolveCapabilities(manifest?: ModelManifest | null): Capability[] {
  if (!manifest || !manifest.checkpointLoaded || !manifest.checkpointHashVerified || manifest.benchmarkStatus !== "passed") {
    return baselineCapabilities;
  }
  const passed = new Set(manifest.capabilities.filter(item => item.benchmarkPassed).map(item => item.id));
  return baselineCapabilities.map(item => passed.has(item.id)
    ? { ...item, level: "verified", evidence: `Verified by model ${manifest.modelName} v${manifest.version} benchmark` }
    : item);
}

export function getModelConnectionState(manifest?: ModelManifest | null): "not-connected" | "connected-unverified" | "verified" {
  if (!manifest || !manifest.checkpointLoaded) return "not-connected";
  if (!manifest.checkpointHashVerified || manifest.benchmarkStatus !== "passed") return "connected-unverified";
  return "verified";
}
