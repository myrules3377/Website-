import { describe, expect, it } from "vitest";
import { generateUniversalProject, inferUniversalTarget } from "./universalProjectGenerator";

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
});
