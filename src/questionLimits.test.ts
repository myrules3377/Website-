import { describe, expect, it } from "vitest";
import { parseQuestionLimit, QUESTION_LIMIT_OPTIONS } from "./questionLimits";

describe("requirements question limits", () => {
  it("offers zero, the fixed presets, and fifteen", () => {
    expect(QUESTION_LIMIT_OPTIONS).toEqual([0, 5, 6, 7, 8, 9, 10, 15]);
  });
  it("accepts zero and custom integer limits", () => {
    expect(parseQuestionLimit("0", "15")).toBe(0);
    expect(parseQuestionLimit("custom", "37")).toBe(37);
    expect(parseQuestionLimit("custom", "10000")).toBe(10000);
  });
  it("rejects invalid custom limits", () => {
    expect(parseQuestionLimit("custom", "-1")).toBeNull();
    expect(parseQuestionLimit("custom", "1.5")).toBeNull();
    expect(parseQuestionLimit("custom", "10001")).toBeNull();
  });
});
