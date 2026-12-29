import { inferUniversalTarget } from "./universalProjectGenerator";

export type PromptPlan = {
  target: string;
  projectName: string;
  originalPrompt: string;
  requirements: string[];
  qualityGates: string[];
  warnings: string[];
  complexity: "small" | "medium" | "large";
  isThreeDimensionalGame: boolean;
};

const splitRequirements = (prompt: string): string[] => {
  const normalized = prompt
    .replace(/\b(with|including|featuring|must have|should have|requirements?:)\b/gi, "|")
    .replace(/[,;\n]+/g, "|")
    .split("|")
    .map(part => part.trim().replace(/^[,.:\-\s]+|[,.:\-\s]+$/g, ""))
    .filter(part => part.length >= 3);
  const unique = new Map<string, string>();
  for (const item of normalized) {
    const key = item.toLowerCase().replace(/\s+/g, " ");
    if (!unique.has(key)) unique.set(key, item);
  }
  return [...unique.values()].slice(0, 30);
};

/**
 * Local prompt preflight. This is deterministic requirement organization,
 * not an AI model and not proof that the request has been fully understood.
 */
export function analyzePrompt(prompt: string, projectName = "Generated Project"): PromptPlan {
  const originalPrompt = prompt.trim();
  const words = originalPrompt.split(/\s+/).filter(Boolean);
  const target = inferUniversalTarget(originalPrompt);
  const isThreeDimensionalGame = /\b(3d|three[ -]?dimensional|three\.js|webgl)\b/i.test(originalPrompt)
    && /\b(game|runner|racing|shooter|platformer)\b/i.test(originalPrompt);
  const requirements = splitRequirements(originalPrompt);
  const warnings: string[] = [];
  if (isThreeDimensionalGame) {
    warnings.push("3D game requested, but the current built-in game scaffold is 2D Canvas. Do not treat it as a completed 3D implementation.");
  }
  if (words.length < 8) warnings.push("Prompt is short. Add user roles, main screens, core actions and expected output for more reliable results.");
  if (!/\b(test|testing|validate|validation|security|secure|accessib|responsive|offline|performance)\b/i.test(originalPrompt)) {
    warnings.push("No explicit quality constraints detected. Consider specifying tests, security, accessibility, responsiveness and performance.");
  }
  const complexity: PromptPlan["complexity"] = words.length > 100 || requirements.length >= 8
    ? "large"
    : words.length > 35 || requirements.length >= 4 ? "medium" : "small";
  return {
    target,
    projectName: projectName.trim() || "Generated Project",
    originalPrompt,
    requirements,
    qualityGates: ["Preserve the requested platform and existing project behavior", "Validate relative file paths and avoid duplicate files", "Run available static checks and report skipped checks", "Do not claim a build or runtime test unless it actually ran"],
    warnings,
    complexity,
    isThreeDimensionalGame,
  };
}

export function formatPromptPlan(plan: PromptPlan): string {
  return [
    "LOCAL PROMPT PREFLIGHT (deterministic; not AI verification)",
    `Project: ${plan.projectName}`,
    `Target: ${plan.target}`,
    `Estimated complexity: ${plan.complexity}`,
    "Requirements:",
    ...(plan.requirements.length ? plan.requirements.map((item, index) => `${index + 1}. ${item}`) : ["1. Preserve the user's full original request; no separate feature list was detected."]),
    "Quality gates:",
    ...plan.qualityGates.map(item => `- ${item}`),
    ...(plan.warnings.length ? ["Warnings:", ...plan.warnings.map(item => `- ${item}`)] : []),
  ].join("\n");
}
