export const QUESTION_LIMIT_OPTIONS = [0, 5, 6, 7, 8, 9, 10, 15] as const;

export function parseQuestionLimit(selection: string, customValue: string): number | null {
  const value = selection === "custom" ? Number(customValue) : Number(selection);
  if (!Number.isSafeInteger(value) || value < 0 || value > 10000) return null;
  return value;
}
