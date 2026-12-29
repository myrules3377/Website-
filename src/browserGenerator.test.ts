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


describe("browser Notes Manager generation", () => {
  const files = generateBrowserWebsite(
    "My First Project",
    "Create a premium Notes Manager with create, edit, delete, search, pin, sort, localStorage and dark mode."
  );
  const byName = (name: string) => files.find(file => file.name === name)?.content ?? "";

  it("generates a real notes workspace with its core controls", () => {
    expect(byName("index.html")).toContain('id="searchInput"');
    expect(byName("index.html")).toContain('id="newNoteBtn"');
    expect(byName("index.html")).toContain('id="sortSelect"');
    expect(byName("app.js")).toContain('data-action="pin"');
    expect(byName("app.js")).toContain("localStorage");
    expect(byName("style.css")).toContain("@media");
  });

  it("produces syntactically valid generated JavaScript", () => {
    expect(() => new Function(byName("app.js"))).not.toThrow();
  });
});

describe("combined Calculator + To-Do + Notes generation", () => {
  const files = generateBrowserWebsite(
    "My First Project",
    "Build one website with a Calculator, To-Do task manager, and Notes Manager. Include edit, delete, complete, search, filters, pin, sort, localStorage, dark and light themes, and mobile responsive design."
  );
  const byName = (name: string) => files.find(file => file.name === name)?.content ?? "";

  it("creates one responsive project with three separate tool tabs", () => {
    const html = byName("index.html");
    expect(files.map(file => file.name)).toEqual(["index.html", "style.css", "app.js", "README.md"]);
    expect(html).toContain('data-tab="calculator"');
    expect(html).toContain('data-tab="tasks"');
    expect(html).toContain('data-tab="notes"');
    expect(html).toContain('id="panel-calculator"');
    expect(html).toContain('id="panel-tasks"');
    expect(html).toContain('id="panel-notes"');
    expect((html.match(/<iframe\b/g) ?? []).length).toBe(3);
    expect(byName("README.md")).toContain("Calculator, To-Do Manager and Notes Manager");
  });

  it("embeds all three tools with their real controls and valid scripts", () => {
    const html = byName("index.html");
    const encodedDocuments = [...html.matchAll(/<iframe\b[^>]*srcdoc="([^"]*)"/g)].map(match => match[1]);
    expect(encodedDocuments).toHaveLength(3);

    const documents = encodedDocuments.map(value => value
      .replace(/&quot;/g, '"')
      .replace(/&lt;/g, "<")
      .replace(/&gt;/g, ">")
      .replace(/&amp;/g, "&"));

    const scripts = documents.map(document => document.match(/<script>([\s\S]*?)<\/script>/)?.[1] ?? "");
    expect(scripts.every(script => script.length > 0)).toBe(true);
    scripts.forEach(script => expect(() => new Function(script)).not.toThrow());

    expect(documents[0]).toContain('data-action="equals"');
    expect(documents[1]).toContain('id="taskForm"');
    expect(documents[2]).toContain('id="searchInput"');
  });

  it("supports tab switching, saved shell theme, and responsive layout", () => {
    expect(byName("app.js")).toContain('querySelectorAll("[data-tab]")');
    expect(byName("app.js")).toContain("vip-all-in-one-shell-theme");
    expect(byName("style.css")).toContain("@media(max-width:600px)");
    expect(byName("style.css")).toContain("body.light");
  });
});
