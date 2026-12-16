import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "@/App";
import { registerMotion } from "@/motion/register";
import "@/index.css";
import "@/styles/folio.css";

registerMotion();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>
);
