import { describe, expect, it } from "vitest";
import { generateUniversalProject, inferUniversalTarget, isLegacyTemplatePrompt } from "./universalProjectGenerator";

describe("universal project scaffold routing", () => {
  it("routes Android media-player prompts to a native Kotlin project", () => {
    expect(inferUniversalTarget("Build an offline VLC-style Android media player APK")).toBe("android-kotlin");
    const result = generateUniversalProject("Pocket Player", "Build an offline VLC-style Android media player APK");
    expect(result.target).toBe("android-kotlin");
    expect(result.files.map(file => file.path)).toContain("app/build.gradle.kts");
    expect(result.files.map(file => file.path)).toContain("app/src/main/AndroidManifest.xml");
    expect(result.files.some(file => file.path.endsWith("MainActivity.kt"))).toBe(true);
    const kotlin = result.files.find(file => file.path.endsWith("MainActivity.kt"))?.content ?? "";
    expect(kotlin).toContain("ExoPlayer");
    expect(kotlin).toContain("ActivityResultContracts.OpenDocument");
    expect(kotlin).toContain("PlayerSurface");
  });

  it("routes general prompts to an editable multi-file web app scaffold", () => {
    const result = generateUniversalProject("Security Dashboard", "Create a local security dashboard with a list and search");
    expect(result.target).toBe("web");
    expect(result.files.map(file => file.path)).toEqual(["index.html", "style.css", "app.js", "README.md"]);
    expect(result.files.find(file => file.path === "app.js")?.content).toContain("addEventListener");
  });
  it.each([
    ["Create a Flutter app", "flutter"],
    ["Build an iOS SwiftUI app", "ios-swift"],
    ["Create a Windows desktop app", "desktop-electron"],
    ["Build a 2D game", "game-canvas"],
    ["Create a REST API backend", "backend-node"],
    ["Design a SQLite database", "database-sql"]
  ] as const)("routes extended target: %s", (prompt, target) => {
    const result = generateUniversalProject("Demo", prompt);
    expect(result.target).toBe(target);
    expect(result.files.some(file => file.path === "README.md")).toBe(true);
  });

});


describe("legacy template intent detection", () => {
  it("keeps notes as a feature from hijacking a larger website request", () => {
    expect(isLegacyTemplatePrompt("Create a professional VIP Online Learning Management Website with courses, video lessons, quizzes, study notes and certificates")).toBe(false);
  });
  it("recognizes direct requests for the three supported starter tools", () => {
    expect(isLegacyTemplatePrompt("Create a professional Notes Manager website with search")).toBe(true);
    expect(isLegacyTemplatePrompt("Build a calculator app")).toBe(true);
    expect(isLegacyTemplatePrompt("Build a calculator")).toBe(true);
    expect(isLegacyTemplatePrompt("Make a To-Do list app")).toBe(true);
    expect(isLegacyTemplatePrompt("Create a simple To-Do app")).toBe(true);
  });
});
