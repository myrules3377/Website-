import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode><App /></React.StrictMode>
);

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    (() => { const base = new URL("./", window.location.href); const script = new URL("sw.js", base); return navigator.serviceWorker.register(script.toString(), { scope: base.pathname }); })()
      .catch(() => { /* Offline cache is an enhancement; the workspace still works online. */ });
  });
}
