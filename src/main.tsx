import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode><App /></React.StrictMode>
);

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    const base = new URL("./", window.location.href);
    const script = new URL("sw.js", base);
    navigator.serviceWorker.register(script.toString(), {
      scope: base.pathname,
      updateViaCache: "none"
    }).then(registration => registration.update())
      .catch(() => {
        // Offline caching is optional; generation still works in the current tab.
      });
  });
}
