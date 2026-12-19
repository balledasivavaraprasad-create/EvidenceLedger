import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "@/App";
import { registerMotion } from "@/motion/register";
import "@/index.css";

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
