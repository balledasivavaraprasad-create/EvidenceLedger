import { Component, Suspense, useRef, type ReactNode } from "react";
import { Outlet, useLocation } from "react-router-dom";
import { useInteractiveCards, usePageEntrance } from "@/motion/workspaceMotion";

class ViewRecovery extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() {
    if (this.state.failed) return <section role="alert" className="workspace-view-status"><h1>This view couldn’t load.</h1><p>Your navigation is still available. Reload to try this view again.</p><button type="button" onClick={() => window.location.reload()}>Reload view</button></section>;
    return this.props.children;
  }
}

function ViewContent() {
  const root = useRef<HTMLDivElement>(null);
  usePageEntrance(root);
  useInteractiveCards(root);
  return <div ref={root} className="studio-route"><Outlet /></div>;
}

/** Keep the shell interactive while a new route chunk downloads or fails. */
export function WorkspaceView() {
  const { pathname } = useLocation();
  return <ViewRecovery key={pathname}><Suspense fallback={<div className="workspace-view-status" role="status" aria-live="polite">Opening view…</div>}><ViewContent /></Suspense></ViewRecovery>;
}
