import { describe, expect, it } from "vitest";
import { analyzePrompt, formatPromptPlan } from "./promptPlanner";

describe("local prompt planner", () => {
  it("detects a Flutter target and extracts feature requirements", () => {
    const plan = analyzePrompt("Build a Flutter app with login, offline notes, search and backup. Include tests and security.", "Notes");
    expect(plan.target).toBe("flutter");
    expect(plan.requirements.some(item => /login/i.test(item))).toBe(true);
    expect(plan.requirements.some(item => /offline notes/i.test(item))).toBe(true);
    expect(plan.qualityGates.length).toBeGreaterThan(0);
  });

  it("warns honestly when a 3D game is routed to the current 2D starter", () => {
    const plan = analyzePrompt("Create a 3D endless runner game using WebGL with lanes and obstacles");
    expect(plan.isThreeDimensionalGame).toBe(true);
    expect(plan.warnings.some(item => /current built-in game scaffold is 2D Canvas/i.test(item))).toBe(true);
  });

  it("classifies larger prompts and preserves the original request", () => {
    const prompt = "Create a full application with login, profiles, dashboard, search, reports, notifications, settings, export, admin and tests.";
    const plan = analyzePrompt(prompt);
    expect(plan.complexity).toBe("large");
    expect(plan.originalPrompt).toBe(prompt);
    expect(formatPromptPlan(plan)).toContain("not AI verification");
  });
});
