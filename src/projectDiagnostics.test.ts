import { describe, expect, it } from "vitest";
import { diagnoseProject } from "./projectDiagnostics";

describe("offline project diagnostics", () => {
  it("reports empty files and unsafe paths", () => {
    const results = diagnoseProject([{ path: "../secret.js", content: "" }]);
    expect(results.some(item => item.severity === "error" && item.message.includes("Unsafe"))).toBe(true);
    expect(results.some(item => item.message === "File is empty.")).toBe(true);
  });

  it("reports duplicate paths", () => {
    const results = diagnoseProject([{ path: "src/app.js", content: "a" }, { path: "src/app.js", content: "b" }]);
    expect(results.some(item => item.message === "Duplicate file path.")).toBe(true);
  });

  it("checks HTML declarations and missing local assets", () => {
    const results = diagnoseProject([{ path: "index.html", content: '<html><head><link rel="stylesheet" href="missing.css"></head><body><script src="missing.js"></script></body></html>' }]);
    expect(results.some(item => item.message.includes("doctype"))).toBe(true);
    expect(results.some(item => item.message.includes("missing.css"))).toBe(true);
    expect(results.some(item => item.message.includes("missing.js"))).toBe(true);
  });

  it("accepts a valid linked web project", () => {
    const results = diagnoseProject([
      { path: "index.html", content: '<!doctype html><html><head><link rel="stylesheet" href="style.css"></head><body><script src="app.js"></script></body></html>' },
      { path: "style.css", content: "body { margin: 0 }" },
      { path: "app.js", content: 'console.log("ready")' }
    ]);
    expect(results).toEqual([]);
  });
});
