import { Loader2 } from "@/components/icons";
import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "@/lib/auth/AuthContext";

export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { status } = useAuth();
  const location = useLocation();

  if (status === "loading") {
    return (
      <div className="el-paper-grid flex min-h-dvh items-center justify-center p-6 text-[#131313]">
        <div className="flex items-center gap-3 rounded-xl border border-[#131313]/12 bg-white/90 px-5 py-3.5 shadow-xs">
          <Loader2 className="h-4 w-4 animate-spin text-[#606060]" aria-hidden="true" />
          <span className="font-sans text-sm font-medium">Verifying researcher session…</span>
        </div>
      </div>
    );
  }

  if (status === "unauthenticated") {
    const returnTo = `${location.pathname}${location.search}`;
    return <Navigate to="/auth/sign-in" replace state={{ from: returnTo }} />;
  }

  return <>{children}</>;
}
