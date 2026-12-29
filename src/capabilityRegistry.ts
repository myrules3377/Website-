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

/** Describes shipped deterministic generators and checks, never AI intelligence. */
export const baselineCapabilities: Capability[] = [
  { id: "web", label: "Web project scaffolding", level: "starter", evidence: "Generic HTML/CSS/JavaScript multi-file scaffold" },
  { id: "android", label: "Android project scaffolding", level: "starter", evidence: "Kotlin, Compose and Media3 starter files; build not device-verified" },
  { id: "flutter", label: "Flutter / Dart scaffolding", level: "starter", evidence: "Flutter starter files and routing; Flutter SDK build not verified" },
  { id: "ios", label: "Native iOS scaffolding", level: "starter", evidence: "SwiftUI starter files and routing; Xcode build not verified" },
  { id: "desktop", label: "Desktop app scaffolding", level: "starter", evidence: "Electron starter files and routing; packaged app not verified" },
  { id: "games", label: "2D Canvas game scaffolding", level: "starter", evidence: "Browser Canvas starter files; gameplay QA not verified" },
  { id: "backend", label: "Node.js backend scaffolding", level: "starter", evidence: "Node server, test starter and environment example; deployment not verified" },
  { id: "database", label: "SQLite schema scaffolding", level: "starter", evidence: "SQL schema and seed files; migration/runtime integration not verified" },
  { id: "debugging", label: "Offline static diagnostics", level: "starter", evidence: "Checks paths, empty files, duplicate paths and selected HTML references; not AI debugging" },
  { id: "project-editing", label: "Owned-model project editing", level: "starter", evidence: "Experimental local-checkpoint proposal endpoint; preserves unrelated files, but model quality is not production-verified" },
  { id: "testing", label: "Static checks and model benchmarks", level: "starter", evidence: "CI unit tests, held-out syntax/completion diagnostics and Python/JSON/JavaScript syntax checks; target runtime builds remain unverified" },
];

/**
 * A model capability becomes verified only after a real checkpoint is loaded,
 * its hash is verified, the overall benchmark passes, and its own benchmark passes.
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
