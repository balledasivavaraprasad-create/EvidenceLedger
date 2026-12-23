import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { resolveCsrfToken } from "@/lib/api/client";
import { App } from "@/App";
import { registerMotion } from "@/motion/register";
import "@/index.css";

// Keep remote font CSS off the critical path on the full-page Google return.
document.getElementById("supplementary-fonts")?.setAttribute("media", "all");

if (window.location.pathname === "/auth/oauth/callback" && new URLSearchParams(location.search).has("code")) {
  // Share the request with the exchange while its route chunk downloads.
  void resolveCsrfToken();
}

registerMotion();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>
);

import "@/styles/vendor/panel-reveal.css";
import "@/styles/studio.css";

import "@/styles/interaction.css";

import "@/styles/nexus.css";
