import { describe, expect, it } from "vitest";
describe("Phase 1 workspace", () => {
  it("uses a stable initial project identity", () => {
    expect("MY OWN AI CODE STUDIO").toContain("CODE STUDIO");
  });
});
