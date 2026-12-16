import { ArrowLeft } from "lucide-react";
import { useRef, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { LedgerMark } from "@/components/ui/LedgerMark";
import { usePageEntrance } from "@/motion/workspaceMotion";

export interface AuthShellProps {
  eyebrow: string;
  title: string;
  subtitle: string;
  children: ReactNode;
  footer?: ReactNode;
}

export function AuthShell({ eyebrow, title, subtitle, children, footer }: AuthShellProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  usePageEntrance(containerRef, title);

  return (
    <div ref={containerRef} className="el-auth">
      <a href="#auth-main" className="skip-link visually-hidden">Skip to form</a>
      <header className="auth-header">
        <Link to="/" className="auth-brand"><LedgerMark className="folio-mark" /> EvidenceLedger</Link>
        <Link to="/" className="auth-back"><ArrowLeft size={16} aria-hidden="true" /> Back to home</Link>
      </header>
      <main id="auth-main" className="auth-layout">
        <aside className="auth-intro" data-motion="rise">
          <p className="auth-eyebrow"><span />{eyebrow}</p>
          <h1>{title}</h1>
          <p className="auth-subtitle">{subtitle}</p>
          <div className="auth-side-note">
            <svg viewBox="0 0 300 72" fill="none" aria-hidden="true" className="auth-trace">
              <path d="M4 54H80L112 18H190L221 39H296" stroke="currentColor" strokeWidth="1.5" />
              {[ [4,54], [80,54], [112,18], [190,18], [221,39], [296,39] ].map(([x,y]) => <circle key={x} cx={x} cy={y} r="3.5" fill="currentColor" />)}
            </svg>
            <h2>Research, grounded in evidence.</h2>
            <p>Discover papers, examine findings and follow citations back to their sources.</p>
          </div>
        </aside>
        <section className="auth-form-panel" data-motion="rise" aria-label={title}>
          {children}
          {footer && <div className="auth-footer">{footer}</div>}
        </section>
      </main>
    </div>
  );
}
