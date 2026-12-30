import { describe, expect, it } from "vitest";
import { generateCoinCollectorGame } from "./gameTemplate";

describe("offline 2D game template", () => {
  it("creates a playable three-file HTML canvas game", () => {
    const files = generateCoinCollectorGame("My Coin Game");
    expect(files.map(file => file.path)).toEqual(["index.html", "style.css", "app.js"]);
    expect(files[0].content).toContain("My Coin Game");
    expect(files[0].content).toContain('id="game"');
    expect(files[1].content).toContain(".touch-controls");
    expect(files[2].content).toContain("requestAnimationFrame");
    expect(files[2].content).toContain("placeCoin");
    expect(files[2].content).toContain('hold("left", "arrowleft")');
  });

  it("escapes project titles before inserting them into HTML", () => {
    const files = generateCoinCollectorGame('<script>alert("x")</script>');
    expect(files[0].content).not.toContain('<script>alert("x")</script>');
    expect(files[0].content).toContain("&lt;script&gt;");
  });
});
