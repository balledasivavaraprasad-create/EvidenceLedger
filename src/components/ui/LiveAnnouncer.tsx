import { createContext, useCallback, useContext, useState, type ReactNode } from "react";

interface AnnouncerContextValue {
  announce: (message: string, politeness?: "polite" | "assertive") => void;
}

const AnnouncerContext = createContext<AnnouncerContextValue | null>(null);

export function LiveAnnouncerProvider({ children }: { children: ReactNode }) {
  const [politeMsg, setPoliteMsg] = useState("");
  const [assertiveMsg, setAssertiveMsg] = useState("");

  const announce = useCallback((message: string, politeness: "polite" | "assertive" = "polite") => {
    if (politeness === "assertive") {
      setAssertiveMsg("");
      globalThis.requestAnimationFrame(() => setAssertiveMsg(message));
    } else {
      setPoliteMsg("");
      globalThis.requestAnimationFrame(() => setPoliteMsg(message));
    }
  }, []);

  return (
    <AnnouncerContext.Provider value={{ announce }}>
      {children}
      <div aria-live="polite" aria-atomic="true" className="visually-hidden">
        {politeMsg}
      </div>
      <div aria-live="assertive" aria-atomic="true" className="visually-hidden">
        {assertiveMsg}
      </div>
    </AnnouncerContext.Provider>
  );
}

export function useAnnouncer(): AnnouncerContextValue {
  const ctx = useContext(AnnouncerContext);
  if (!ctx) {
    return {
      announce: () => undefined,
    };
  }
  return ctx;
}
