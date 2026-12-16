import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  Bell,
  Brain,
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
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { LedgerMark } from "@/components/ui/LedgerMark";
import { watchlistsApi } from "@/lib/api/comparability";
import { useAuth } from "@/lib/auth/AuthContext";
import { useInteractiveCards, usePageEntrance } from "@/motion/workspaceMotion";

const NAV_ITEMS = [
  { to: "/app", label: "Overview", icon: Compass, end: true },
  { to: "/app/search", label: "Discover literature", icon: Search },
  { to: "/app/projects", label: "Projects", icon: FolderKanban },
  { to: "/app/evidence", label: "Evidence & comparisons", icon: GitCompare },
  { to: "/app/history", label: "Research history", icon: History },
  { to: "/app/memory", label: "Personal memory", icon: Brain },
];

const ACCOUNT_ITEMS = [
  { to: "/app/profile", label: "Profile", icon: User },
  { to: "/app/settings", label: "Account settings", icon: Settings, end: true },
  { to: "/app/settings/security", label: "Security", icon: Shield },
];

export function AppShellLayout() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const contentRef = useRef<HTMLDivElement>(null);
  const drawerRef = useRef<HTMLElement>(null);

  useEffect(() => {
    if (!mobileNavOpen) return;
    const previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const drawer = drawerRef.current;
    drawer?.querySelector<HTMLButtonElement>('[aria-label="Close workspace navigation"]')?.focus();

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMobileNavOpen(false);
        return;
      }
      if (event.key !== "Tab" || !drawer) return;
      const focusable = Array.from(drawer.querySelectorAll<HTMLElement>("a[href], button:not([disabled])"))
        .filter((element) => element.getClientRects().length > 0);
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last?.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first?.focus();
      }
    };
    const desktop = window.matchMedia("(min-width: 1024px)");
    const onResize = () => { if (desktop.matches) setMobileNavOpen(false); };
    document.addEventListener("keydown", onKeyDown);
    desktop.addEventListener("change", onResize);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      desktop.removeEventListener("change", onResize);
      document.body.style.overflow = previousOverflow;
      previousFocus?.focus();
    };
  }, [mobileNavOpen]);

  usePageEntrance(contentRef, location.pathname);
  useInteractiveCards(contentRef, location.pathname);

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
    <div className="el-obsidian-grid relative flex h-full flex-col justify-between overflow-hidden p-4 text-[#ECEAE4]">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-[#e28d63]/70 to-transparent"
      />
      <div className="space-y-6">
        <div className="flex items-center justify-between px-2 pt-1">
          <Link
            to="/"
            onClick={() => setMobileNavOpen(false)}
            className="group inline-flex items-center gap-2.5 font-sans text-sm font-semibold tracking-[-0.02em] text-white transition-colors hover:text-[#ecb499]"
          >
            <LedgerMark className="workspace-brand-mark" />
            <span className="flex flex-col leading-none">
              <span>EvidenceLedger</span>
              <span className="mt-1 font-mono text-[9px] tracking-[0.16em] text-[#998875] uppercase">
                Research workspace
              </span>
            </span>
          </Link>
          <button
            type="button"
            onClick={() => setMobileNavOpen(false)}
            aria-label="Close workspace navigation"
            className="rounded-lg p-1.5 text-[#b1a394] hover:bg-white/10 hover:text-white lg:hidden"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <nav aria-label="Primary research navigation" className="space-y-1">
          <p className="px-2.5 pb-1 font-mono text-[10px] tracking-[0.14em] text-[#968776] uppercase">
            Workspace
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
                  `group relative flex items-center gap-3 rounded-lg px-3 py-2.5 font-sans text-xs font-medium transition-all duration-200 ${
                    isActive
                      ? "workspace-nav-active border text-white"
                      : "border border-transparent text-[#d6cec5] hover:translate-x-0.5 hover:bg-white/[0.06] hover:text-white"
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    {isActive ? (
                      <span
                        aria-hidden="true"
                        className="absolute top-2 bottom-2 left-0.5 w-[2px] rounded-full bg-white"
                      />
                    ) : null}
                    <Icon
                      className={`h-4 w-4 shrink-0 transition-transform duration-200 ${
                        isActive ? "scale-105" : "group-hover:scale-105 group-hover:text-[#ecb499]"
                      }`}
                      aria-hidden="true"
                    />
                    <span>{item.label}</span>
                  </>
                )}
              </NavLink>
            );
          })}
        </nav>

        <nav aria-label="Account and security navigation" className="space-y-1">
          <p className="px-2.5 pb-1 font-mono text-[10px] tracking-[0.14em] text-[#968776] uppercase">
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
                  `group relative flex items-center gap-3 rounded-lg px-3 py-2.5 font-sans text-xs font-medium transition-all duration-200 ${
                    isActive
                      ? "workspace-nav-active border text-white"
                      : "border border-transparent text-[#d6cec5] hover:translate-x-0.5 hover:bg-white/[0.06] hover:text-white"
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    {isActive ? (
                      <span
                        aria-hidden="true"
                        className="absolute top-2 bottom-2 left-0.5 w-[2px] rounded-full bg-white"
                      />
                    ) : null}
                    <Icon
                      className={`h-4 w-4 shrink-0 transition-transform duration-200 ${
                        isActive ? "scale-105" : "group-hover:scale-105 group-hover:text-[#ecb499]"
                      }`}
                      aria-hidden="true"
                    />
                    <span>{item.label}</span>
                  </>
                )}
              </NavLink>
            );
          })}
        </nav>
      </div>

      <div className="space-y-3 border-t border-white/10 pt-4">
        <div className="rounded-xl border border-white/12 bg-white/[0.04] p-3">
          <div className="flex items-center justify-between gap-2">
            <span className="truncate font-sans text-xs font-semibold text-white">
              {user?.full_name || "Researcher"}
            </span>
            <span className="rounded border border-[#e28d63]/30 bg-[#ad4f20]/20 px-1.5 py-0.5 font-mono text-[10px] text-[#ecb499] uppercase">
              {user?.role ?? "researcher"}
            </span>
          </div>
          <p className="mt-0.5 truncate font-mono text-[11px] text-[#b1a394]">
            @{user?.username ?? "pending"}
          </p>
          <p className="mt-2 inline-flex items-center gap-1.5 font-mono text-[10px] text-[#9f8e7b]">
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                user?.totp_enabled ? "bg-[#34D399]" : "bg-[#FBBF24]"
              }`}
              aria-hidden="true"
            />
            <span>2FA: {user?.totp_enabled ? "Active ✓" : "Recommended"}</span>
          </p>
        </div>

        <button
          type="button"
          onClick={() => {
            void handleLogout();
          }}
          className="flex w-full items-center justify-center gap-2 rounded-lg border border-white/14 bg-white/[0.04] px-3 py-2 font-sans text-xs font-medium text-[#e1dbd5] transition-all duration-200 hover:border-[#EF4444]/40 hover:bg-[#991B1B]/25 hover:text-[#FECACA]"
        >
          <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Sign out</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="el-app el-paper-grid flex min-h-dvh text-[#16130f]">
      <a href="#workspace-main" className="skip-link visually-hidden">
        Skip to research workspace
      </a>

      {/* Desktop persistent obsidian rail */}
      <aside
        aria-label="Workspace sidebar"
        className="hidden w-64 shrink-0 border-r border-[#16130f]/12 bg-[#0c0b09] lg:block"
      >
        <div className="sticky top-0 h-dvh overflow-y-auto">{navContent}</div>
      </aside>

      {/* Mobile slide-over drawer */}
      {mobileNavOpen ? (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-[#0c0b09]/65 backdrop-blur-xs"
            aria-hidden="true"
            onClick={() => setMobileNavOpen(false)}
          />
          <aside
            ref={drawerRef}
            role="dialog"
            aria-modal="true"
            aria-label="Mobile workspace navigation"
            className="workspace-drawer relative z-10 h-full w-72 max-w-[85vw] bg-[#0c0b09] shadow-2xl"
          >
            {navContent}
          </aside>
        </div>
      ) : null}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 border-b border-[#16130f]/10 bg-[#F9F7F1]/88 backdrop-blur-md">
          <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setMobileNavOpen(true)}
                aria-label="Open workspace menu"
                className="flex h-9 w-9 items-center justify-center rounded-lg border border-[#16130f]/14 bg-white text-[#16130f] hover:bg-[#EFECE4] lg:hidden"
              >
                <Menu className="h-4 w-4" aria-hidden="true" />
              </button>
              <div className="flex items-center gap-2.5">
                <span
                  aria-hidden="true"
                  className="flex h-6 w-6 items-center justify-center rounded-md border border-[#ad4f20]/20 bg-[#ad4f20]/8"
                >
                  <Activity className="h-3.5 w-3.5 text-[#ad4f20]" />
                </span>
                <span className="hidden font-mono text-[11px] text-[#6d6052] sm:inline">
                  Ledger /
                </span>
                <span className="font-sans text-sm font-semibold tracking-[-0.015em] text-[#16130f]">
                  {activeSectionTitle}
                </span>
              </div>
            </div>

            <div className="flex items-center gap-2.5">
              <Link
                to="/app/evidence#watchlists"
                className="inline-flex items-center gap-1.5 rounded-full border border-[#16130f]/14 bg-white px-3 py-1.5 font-mono text-[11px] font-medium text-[#4f4538] transition-all duration-200 hover:-translate-y-0.5 hover:border-[#ad4f20]/40 hover:text-[#ad4f20]"
              >
                <Bell className="h-3.5 w-3.5 text-[#ad4f20]" aria-hidden="true" />
                <span className="hidden sm:inline">Watchlists:</span>
                <span className="tabular-nums">{watchlistCount}</span>
              </Link>

              <Link
                to="/"
                className="hidden rounded-full border border-[#16130f]/14 bg-white px-3 py-1.5 font-sans text-xs font-medium text-[#4f4538] transition-all duration-200 hover:-translate-y-0.5 hover:border-[#16130f]/30 hover:text-[#16130f] sm:inline-flex"
              >
                Home
              </Link>

              <Link
                to="/app/profile"
                className="inline-flex items-center gap-1.5 rounded-full bg-[#16130f] px-3 py-1.5 font-mono text-[11px] text-[#F4F2ED] transition-all duration-200 hover:-translate-y-0.5 hover:bg-[#2c261f]"
              >
                <span className="h-1.5 w-1.5 rounded-full bg-[#34D399]" aria-hidden="true" />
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
          className="relative mx-auto w-full max-w-6xl flex-1 px-4 py-7 outline-none sm:px-6 lg:px-8"
        >
          <div
            data-motion="route-rule"
            aria-hidden="true"
            className="pointer-events-none absolute top-0 right-4 left-4 h-[2px] rounded-full bg-gradient-to-r from-[#ad4f20] via-[#e28d63] to-[#1B7F5C] opacity-0 sm:right-6 sm:left-6 lg:right-8 lg:left-8"
          />
          <div key={location.pathname} className="workspace-page"><Outlet /></div>
        </main>
      </div>
    </div>
  );
}
