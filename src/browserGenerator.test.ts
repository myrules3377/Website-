import { describe, expect, it } from "vitest";
import { generateBrowserWebsite } from "./browserGenerator";

describe("browser calculator generation", () => {
  const files = generateBrowserWebsite(
    "My First Project",
    "Create a modern VIP calculator website with working buttons, dark mode, and a mobile-friendly layout."
  );
  const byName = (name: string) => files.find(file => file.name === name)?.content ?? "";

  it("generates a real calculator instead of a generic landing page", () => {
    expect(files.map(file => file.name)).toEqual(["index.html", "style.css", "app.js", "README.md"]);
    expect(byName("index.html")).toContain('data-action="equals"');
    expect(byName("index.html")).toContain('data-action="clear"');
    expect(byName("index.html")).toContain('id="themeToggle"');
    expect(byName("app.js")).toContain("function calculate(source)");
  });

  it("includes arithmetic, theme switching, and responsive styling", () => {
    expect(byName("app.js")).toContain("Cannot divide by zero");
    expect(byName("app.js")).toContain('localStorage.setItem("vip-calculator-theme"');
    expect(byName("style.css")).toContain("@media(max-width:420px)");
    expect(byName("style.css")).toContain("body.light");
  });

  it("produces syntactically valid JavaScript", () => {
    expect(() => new Function(byName("app.js"))).not.toThrow();
  });
});

describe("browser To-Do List generation", () => {
  const files = generateBrowserWebsite(
    "My First Project",
    "Create a modern VIP To-Do List website with add, complete, edit, delete, filters, counters, localStorage and dark/light mode."
  );
  const byName = (name: string) => files.find(file => file.name === name)?.content ?? "";

  it("generates the four real project files and required interface", () => {
    expect(files.map(file => file.name)).toEqual(["index.html", "style.css", "app.js", "README.md"]);
    expect(byName("index.html")).toContain('id="taskForm"');
    expect(byName("index.html")).toContain('id="taskInput"');
    expect(byName("index.html")).toContain('data-filter="all"');
    expect(byName("index.html")).toContain('data-filter="active"');
    expect(byName("index.html")).toContain('data-filter="completed"');
    expect(byName("index.html")).toContain('id="totalCount"');
    expect(byName("index.html")).toContain('id="completedCount"');
  });

  it("implements task operations, persistence, themes and responsive styling", () => {
    expect(byName("app.js")).toContain('localStorage.setItem(KEY');
    expect(byName("app.js")).toContain('textContent="Edit"');
    expect(byName("app.js")).toContain('textContent="Delete"');
    expect(byName("app.js")).toContain('t.done=cb.checked');
    expect(byName("app.js")).toContain('filter=b.dataset.filter');
    expect(byName("app.js")).toContain('theme.addEventListener');
    expect(byName("style.css")).toContain('@media(max-width:560px)');
    expect(byName("style.css")).toContain('body.light');
  });

  it("produces syntactically valid generated JavaScript", () => {
    expect(() => new Function(byName("app.js"))).not.toThrow();
  });
});
