import { describe, expect, it } from "vitest";
import { detectExtendedTarget, generateExtendedProject } from "./extendedPlatformGenerator";

describe("extended platform starter generators", () => {
  const cases = [
    ["Build a Flutter app", "flutter", "pubspec.yaml"],
    ["Create an iOS SwiftUI app", "ios-swift", "Sources"],
    ["Create a Windows desktop app", "desktop-electron", "main.cjs"],
    ["Build a 2D game", "game-canvas", "game.js"],
    ["Create a REST API backend", "backend-node", "src/server.js"],
    ["Design a SQLite database", "database-sql", "database/schema.sql"]
  ] as const;
  it.each(cases)("generates %s", (prompt, target, expectedPath) => {
    expect(detectExtendedTarget(prompt)).toBe(target);
    const files = generateExtendedProject("Demo", prompt, target);
    expect(files.some(file => file.path === expectedPath || file.path.startsWith(expectedPath + "/"))).toBe(true);
    expect(files.some(file => file.path === "README.md")).toBe(true);
    expect(files.every(file => file.content.length > 0)).toBe(true);
  });
});
