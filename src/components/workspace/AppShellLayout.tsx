import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  Bell,
  Compass,
  FolderKanban,
  GitCompare,
  History,
  LogOut,
  Menu,
  Search,
  Settings,
  Shield,
  User,
  X,
} from "lucide-react";
import { useMemo, useRef, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { watchlistsApi } from "@/lib/api/comparability";
import { useAuth } from "@/lib/auth/AuthContext";
import { usePageEntrance } from "@/motion/workspaceMotion";

const NAV_ITEMS = [
  { to: "/app", label: "Dashboard", icon: Compass, end: true },
  { to: "/app/search", label: "Search & Discover", icon: Search },
  { to: "/app/projects", label: "Projects", icon: FolderKanban },
  { to: "/app/evidence", label: "Evidence & Compare", icon: GitCompare },
  { to: "/app/history", label: "Research History", icon: History },
];

const ACCOUNT_ITEMS = [
  { to: "/app/profile", label: "Profile", icon: User },
  { to: "/app/settings", label: "Account Settings", icon: Settings, end: true },
  { to: "/app/settings/security", label: "Security & 2FA", icon: Shield },
];

export function AppShellLayout() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const contentRef = useRef<HTMLDivElement>(null);

  usePageEntrance(contentRef, location.pathname);

  const watchlistsQuery = useQuery({
    queryKey: ["watchlists"],
    queryFn: ({ signal }) => watchlistsApi.list(signal),
    staleTime: 60_000,
  });

  const watchlistCount = watchlistsQuery.data?.length ?? 0;

  const activeSectionTitle = useMemo(() => {
    if (location.pathname.startsWith("/app/papers/")) return "Paper Inspection";
    if (location.pathname.startsWith("/app/projects/")) return "Project Workspace";
    if (location.pathname.startsWith("/app/research/")) return "Research Synthesis";
    const match = [...NAV_ITEMS, ...ACCOUNT_ITEMS].find((item) =>
      item.end ? location.pathname === item.to : location.pathname.startsWith(item.to),
    );
    return match?.label ?? "Research Workspace";
  }, [location.pathname]);

  const handleLogout = async () => {
    await logout();
    navigate("/", { replace: true });
  };

  const navContent = (
    <div className="flex h-full flex-col justify-between p-4 text-[#ECEAE4]">
      <div className="space-y-6">
        <div className="flex items-center justify-between px-2 pt-1">
          <Link
            to="/"
            onClick={() => setMobileNavOpen(false)}
            className="inline-flex items-center gap-2.5 font-sans text-sm font-semibold tracking-[-0.02em] text-white hover:text-[#60A5FA]"
          >
            <span className="flex h-7 w-7 items-center justify-center rounded-md border border-white/20 bg-[#141B28] font-mono text-[11px] font-semibold text-[#60A5FA]">
              EL
            </span>
            <span>EvidenceLedger</span>
          </Link>
          <button
            type="button"
            onClick={() => setMobileNavOpen(false)}
            aria-label="Close workspace navigation"
            className="rounded-lg p-1.5 text-[#9BA6B6] hover:bg-white/10 hover:text-white lg:hidden"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <nav aria-label="Primary research navigation" className="space-y-1">
          <p className="px-2.5 pb-1 font-mono text-[10px] tracking-[0.14em] text-[#7E8A9C] uppercase">
            Ledger Workspace
          </p>
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setMobileNavOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2.5 font-sans text-xs font-medium transition-colors ${
                    isActive
                      ? "bg-[#2563EB] text-white shadow-xs"
                      : "text-[#C8D0DC] hover:bg-white/8 hover:text-white"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <nav aria-label="Account and security navigation" className="space-y-1">
          <p className="px-2.5 pb-1 font-mono text-[10px] tracking-[0.14em] text-[#7E8A9C] uppercase">
            Identity &amp; Security
          </p>
          {ACCOUNT_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setMobileNavOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2.5 font-sans text-xs font-medium transition-colors ${
                    isActive
                      ? "bg-[#2563EB] text-white shadow-xs"
                      : "text-[#C8D0DC] hover:bg-white/8 hover:text-white"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      <div className="space-y-3 border-t border-white/10 pt-4">
        <div className="rounded-xl border border-white/10 bg-white/4 p-3">
          <div className="flex items-center justify-between gap-2">
            <span className="truncate font-sans text-xs font-semibold text-white">
              {user?.full_name || "Researcher"}
            </span>
            <span className="rounded bg-[#2563EB]/25 px-1.5 py-0.5 font-mono text-[10px] text-[#93C5FD] uppercase">
              {user?.role ?? "researcher"}
            </span>
          </div>
          <p className="mt-0.5 truncate font-mono text-[11px] text-[#9BA6B6]">
            @{user?.username ?? "pending"}
          </p>
          <p className="mt-2 font-mono text-[10px] text-[#8492A6]">
            2FA: {user?.totp_enabled ? "Active ✓" : "Recommended"}
          </p>
        </div>

        <button
          type="button"
          onClick={() => {
            void handleLogout();
          }}
          className="flex w-full items-center justify-center gap-2 rounded-lg border border-white/14 bg-white/4 px-3 py-2 font-sans text-xs font-medium text-[#D8DCE3] transition-colors hover:border-[#EF4444]/40 hover:bg-[#991B1B]/25 hover:text-[#FECACA]"
        >
          <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Sign out</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="el-paper-grid flex min-h-dvh text-[#0E141B]">
      <a href="#workspace-main" className="skip-link">
        Skip to research workspace
      </a>

      {/* Desktop persistent obsidian rail */}
      <aside
        aria-label="Workspace sidebar"
        className="hidden w-64 shrink-0 border-r border-[#0E141B]/12 bg-[#080B12] lg:block"
      >
        <div className="sticky top-0 h-dvh overflow-y-auto">{navContent}</div>
      </aside>

      {/* Mobile slide-over drawer */}
      {mobileNavOpen ? (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-[#080B12]/65 backdrop-blur-xs"
            aria-hidden="true"
            onClick={() => setMobileNavOpen(false)}
          />
          <aside
            aria-label="Mobile workspace navigation"
            className="relative z-10 h-full w-72 max-w-[85vw] bg-[#080B12] shadow-2xl"
          >
            {navContent}
          </aside>
        </div>
      ) : null}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 border-b border-[#0E141B]/10 bg-[#F9F7F1]/88 backdrop-blur-md">
          <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setMobileNavOpen(true)}
                aria-label="Open workspace menu"
                className="flex h-9 w-9 items-center justify-center rounded-lg border border-[#0E141B]/14 bg-white text-[#0E141B] hover:bg-[#EFECE4] lg:hidden"
              >
                <Menu className="h-4 w-4" aria-hidden="true" />
              </button>
              <div className="flex items-center gap-2.5">
                <Activity className="h-4 w-4 text-[#2563EB]" aria-hidden="true" />
                <span className="font-sans text-sm font-semibold tracking-[-0.015em] text-[#0E141B]">
                  {activeSectionTitle}
                </span>
              </div>
            </div>

            <div className="flex items-center gap-2.5">
              <Link
                to="/app/evidence#watchlists"
                className="inline-flex items-center gap-1.5 rounded-full border border-[#0E141B]/14 bg-white px-3 py-1.5 font-mono text-[11px] font-medium text-[#3D4756] transition-colors hover:border-[#2563EB]/40 hover:text-[#2563EB]"
              >
                <Bell className="h-3.5 w-3.5 text-[#2563EB]" aria-hidden="true" />
                <span className="hidden sm:inline">Watchlists:</span>
                <span>{watchlistCount}</span>
              </Link>

              <Link
                to="/"
                className="hidden rounded-full border border-[#0E141B]/14 bg-white px-3 py-1.5 font-sans text-xs font-medium text-[#3D4756] hover:border-[#0E141B]/30 hover:text-[#0E141B] sm:inline-flex"
              >
                Public Folio
              </Link>

              <Link
                to="/app/profile"
                className="inline-flex items-center gap-1.5 rounded-full bg-[#0E141B] px-3 py-1.5 font-mono text-[11px] text-[#F4F2ED] hover:bg-[#1D2838]"
              >
                <span>@{user?.username ?? "researcher"}</span>
              </Link>
              {user && !user.totp_enabled ? (
                <Link to="/app/settings/security" className="hidden md:inline-flex">
                  <StatusBadge tone="amber">Enable 2FA</StatusBadge>
                </Link>
              ) : null}
            </div>
          </div>
        </header>

        <main
          id="workspace-main"
          ref={contentRef}
          tabIndex={-1}
          className="mx-auto w-full max-w-6xl flex-1 px-4 py-7 outline-none sm:px-6 lg:px-8"
        >
          <Outlet />
        </main>
      </div>
    </div>
  );
}
