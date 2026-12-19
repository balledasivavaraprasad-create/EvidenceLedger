import { Kbd } from "@/components/vendor/arc/kbd";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  Bell,
  Brain,
  Command,
  Compass,
  FolderKanban,
  GitCompare,
  History,
  LogOut,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Search,
  Settings,
  Shield,
  User,
  X,
} from "@/components/icons";
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { CommandPalette } from "@/components/ui/CommandPalette";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { watchlistsApi } from "@/lib/api/comparability";
import { useAuth } from "@/lib/auth/AuthContext";
import { useInteractiveCards, usePageEntrance } from "@/motion/workspaceMotion";

const NAV_ITEMS = [
  { to: "/app", label: "Dashboard", icon: Compass, end: true },
  { to: "/app/search", label: "Search & Discover", icon: Search },
  { to: "/app/projects", label: "Projects", icon: FolderKanban },
  { to: "/app/evidence", label: "Evidence & Compare", icon: GitCompare },
  { to: "/app/history", label: "Research History", icon: History },
  { to: "/app/memory", label: "Memory & Continuity", icon: Brain },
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
  const mobileDialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (!mobileNavOpen) { mobileDialog.current?.close(); return; }
    const previous = document.activeElement as HTMLElement | null;
    mobileDialog.current?.showModal();
    mobileDialog.current?.querySelector<HTMLButtonElement>('[aria-label="Close workspace navigation"]')?.focus({ preventScroll: true });
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.body.style.overflow = overflow; previous?.focus({ preventScroll: true }); };
  }, [mobileNavOpen]);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [commandOpen, setCommandOpen] = useState(false);
  const contentRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (document.querySelector("dialog[open]") && !commandOpen) return;
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCommandOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [commandOpen]);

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
        className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-[#9c9c9c]/70 to-transparent"
      />
      <div className="space-y-6">
        <div className="flex items-center justify-between px-2 pt-1">
          <Link
            to="/"
            onClick={() => setMobileNavOpen(false)}
            className="group inline-flex items-center gap-2.5 font-sans text-sm font-semibold tracking-[-0.02em] text-white transition-colors hover:text-[#bebebe]"
          >
            <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-[#9c9c9c]/35 bg-[#191919] shadow-inner transition-transform duration-200 group-hover:scale-105">
              <svg width="16" height="16" viewBox="0 0 18 18" fill="none" aria-hidden="true">
                <path
                  d="M3 13.5C6.5 13.5 6.8 4.5 10.5 4.5C12.5 4.5 13.5 7 15 7"
                  stroke="#9c9c9c"
                  strokeWidth="1.8"
                  strokeLinecap="round"
                />
                <circle cx="3" cy="13.5" r="1.6" fill="#34D399" />
                <circle cx="15" cy="7" r="1.6" fill="#F4F2ED" />
              </svg>
            </span>
            <span className="flex flex-col leading-none">
              <span>EvidenceLedger</span>
              <span className="mt-1 font-mono text-[9px] tracking-[0.16em] text-[#8a8a8a] uppercase">
                Folio Console
              </span>
            </span>
          </Link>
          <button
            type="button"
            onClick={() => setMobileNavOpen(false)}
            aria-label="Close workspace navigation"
            className="rounded-lg p-1.5 text-[#a5a5a5] hover:bg-white/10 hover:text-white lg:hidden"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <nav aria-label="Primary research navigation" className="space-y-1">
          <p className="px-2.5 pb-1 font-mono text-[10px] tracking-[0.14em] text-[#898989] uppercase">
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
                  `group relative flex items-center gap-3 rounded-lg px-3 py-2.5 font-sans text-xs font-medium transition-all duration-200 ${
                    isActive
                      ? "border border-[#9c9c9c]/35 bg-[#606060]/90 text-white shadow-[0_6px_18px_-6px_rgba(125,104,71,0.6)]"
                      : "border border-transparent text-[#cfcfcf] hover:translate-x-0.5 hover:bg-white/[0.06] hover:text-white"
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
                        isActive ? "scale-105" : "group-hover:scale-105 group-hover:text-[#bebebe]"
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
          <p className="px-2.5 pb-1 font-mono text-[10px] tracking-[0.14em] text-[#898989] uppercase">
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
                      ? "border border-[#9c9c9c]/35 bg-[#606060]/90 text-white shadow-[0_6px_18px_-6px_rgba(125,104,71,0.6)]"
                      : "border border-transparent text-[#cfcfcf] hover:translate-x-0.5 hover:bg-white/[0.06] hover:text-white"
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
                        isActive ? "scale-105" : "group-hover:scale-105 group-hover:text-[#bebebe]"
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
            <span className="rounded border border-[#9c9c9c]/30 bg-[#606060]/20 px-1.5 py-0.5 font-mono text-[10px] text-[#bebebe] uppercase">
              {user?.role ?? "researcher"}
            </span>
          </div>
          <p className="mt-0.5 truncate font-mono text-[11px] text-[#a5a5a5]">
            @{user?.username ?? "pending"}
          </p>
          <p className="mt-2 inline-flex items-center gap-1.5 font-mono text-[10px] text-[#909090]">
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
          className="flex w-full items-center justify-center gap-2 rounded-lg border border-white/14 bg-white/[0.04] px-3 py-2 font-sans text-xs font-medium text-[#dcdcdc] transition-all duration-200 hover:border-[#EF4444]/40 hover:bg-[#991B1B]/25 hover:text-[#FECACA]"
        >
          <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Sign out</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="el-paper-grid flex min-h-dvh text-[#131313]">
      <a href="#workspace-main" className="skip-link visually-hidden">
        Skip to research workspace
      </a>

      {/* Desktop persistent obsidian rail (collapsible BoardUI pattern) */}
      <aside
        aria-label="Workspace sidebar"
        className={`workspace-navigation hidden shrink-0 border-r border-[#454545]/40 bg-[#121212] transition-[width] duration-200 lg:block ${
          sidebarCollapsed ? "w-[74px]" : "w-64"
        }`}
      >
        <div className="sticky top-0 h-dvh overflow-y-auto">
          {sidebarCollapsed ? (
            <div className="flex h-full flex-col items-center justify-between py-4 text-[#F5F3EE]">
              <div className="flex flex-col items-center gap-4">
                <button
                  type="button"
                  onClick={() => setSidebarCollapsed(false)}
                  aria-label="Expand sidebar"
                  title="Expand sidebar"
                  className="flex h-9 w-9 items-center justify-center rounded-lg border border-white/15 text-[#acacac] hover:bg-white/10 hover:text-white"
                >
                  <PanelLeftOpen className="h-4 w-4" aria-hidden="true" />
                </button>
                <nav aria-label="Collapsed primary navigation" className="flex flex-col gap-1.5">
                  {[...NAV_ITEMS, ...ACCOUNT_ITEMS].map((item) => {
                    const Icon = item.icon;
                    return (
                      <NavLink
                        key={item.to}
                        to={item.to}
                        end={item.end}
                        title={item.label}
                        aria-label={item.label}
                        className={({ isActive }) =>
                          `flex h-9 w-9 items-center justify-center rounded-lg transition-colors ${
                            isActive
                              ? "bg-[#555555] text-white"
                              : "text-[#acacac] hover:bg-white/10 hover:text-white"
                          }`
                        }
                      >
                        <Icon className="h-4 w-4" aria-hidden="true" />
                      </NavLink>
                    );
                  })}
                </nav>
              </div>
              <button
                type="button"
                onClick={() => void handleLogout()}
                aria-label="Sign out"
                title="Sign out"
                className="flex h-9 w-9 items-center justify-center rounded-lg border border-white/15 text-[#acacac] hover:border-[#EF4444]/40 hover:text-[#FECACA]"
              >
                <LogOut className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
          ) : (
            navContent
          )}
        </div>
      </aside>

      {/* Mobile slide-over drawer */}
      <dialog ref={mobileDialog} aria-label="Workspace navigation" className="mobile-navigation-dialog" onCancel={(event) => { event.preventDefault(); setMobileNavOpen(false); }}>
          <div
            className="fixed inset-0 bg-[#0b0b0b]/65 backdrop-blur-xs"
            aria-hidden="true"
            onClick={() => setMobileNavOpen(false)}
          />
          <aside
            aria-label="Mobile workspace navigation"
            className="workspace-navigation relative z-10 h-full w-72 max-w-[85vw] bg-[#0b0b0b] shadow-2xl"
          >
            {navContent}
          </aside>
        </dialog>

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header data-workspace-header className="sticky top-0 z-30 border-b border-[#131313]/10 bg-[#F9F7F1]/88 backdrop-blur-md">
          <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
            <div className="flex min-w-0 items-center gap-3">
              <button
                type="button"
                onClick={() => setMobileNavOpen(true)}
                aria-label="Open workspace menu"
                className="flex h-9 w-9 items-center justify-center rounded-lg border border-[#131313]/14 bg-white text-[#131313] hover:bg-[#EFECE4] lg:hidden"
              >
                <Menu className="h-4 w-4" aria-hidden="true" />
              </button>
              <button
                type="button"
                onClick={() => setSidebarCollapsed((prev) => !prev)}
                aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
                title={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
                className="hidden h-8 w-8 items-center justify-center rounded-lg border border-[#D9D7D0] bg-[#FCFBF8] text-[#585858] hover:bg-[#ECEAE4] hover:text-[#171717] lg:flex"
              >
                {sidebarCollapsed ? (
                  <PanelLeftOpen className="h-4 w-4" aria-hidden="true" />
                ) : (
                  <PanelLeftClose className="h-4 w-4" aria-hidden="true" />
                )}
              </button>
              <div className="flex min-w-0 items-center gap-2.5">
                <span
                  aria-hidden="true"
                  className="flex h-6 w-6 items-center justify-center rounded-md border border-[#606060]/20 bg-[#606060]/8"
                >
                  <Activity className="h-3.5 w-3.5 text-[#606060]" />
                </span>
                <span className="hidden font-mono text-[11px] text-[#626262] sm:inline">
                  Ledger /
                </span>
                <span className="truncate font-sans text-sm font-semibold tracking-[-0.015em] text-[#131313]">
                  {activeSectionTitle}
                </span>
              </div>
            </div>

            <div className="flex items-center gap-2.5">
              <button
                type="button"
                onClick={() => setCommandOpen(true)}
                aria-label="Open command palette (Cmd+K)"
                className="inline-flex min-h-9 min-w-9 justify-center items-center gap-2 rounded-full border border-[#D9D7D0] bg-[#FCFBF8] px-3 py-1.5 font-mono text-[11px] text-[#585858] transition-colors hover:border-[#555555]/45 hover:text-[#171717] sm:inline-flex"
              >
                <Command className="h-3 w-3 text-[#555555]" aria-hidden="true" />
                <span className="hidden sm:inline">Navigate</span>
                <span className="hidden sm:inline"><Kbd keys="mod+k" size="sm" listen /></span>
              </button>
              <Link
                to="/app/evidence#watchlists"
                className="hidden sm:inline-flex items-center gap-1.5 rounded-full border border-[#131313]/14 bg-white px-3 py-1.5 font-mono text-[11px] font-medium text-[#464646] transition-all duration-200 hover:-translate-y-0.5 hover:border-[#606060]/40 hover:text-[#606060]"
              >
                <Bell className="h-3.5 w-3.5 text-[#606060]" aria-hidden="true" />
                <span className="hidden sm:inline">Watchlists:</span>
                <span className="tabular-nums">{watchlistCount}</span>
              </Link>

              <Link
                to="/"
                className="hidden rounded-full border border-[#131313]/14 bg-white px-3 py-1.5 font-sans text-xs font-medium text-[#464646] transition-all duration-200 hover:-translate-y-0.5 hover:border-[#131313]/30 hover:text-[#131313] sm:inline-flex"
              >
                Public Folio
              </Link>

              <Link
                to="/app/profile"
                aria-label="Your profile"
                className="inline-flex items-center gap-1.5 rounded-full bg-[#131313] px-3 py-1.5 font-mono text-[11px] text-[#F4F2ED] transition-all duration-200 hover:-translate-y-0.5 hover:bg-[#272727]"
              >
                <span className="h-1.5 w-1.5 rounded-full bg-[#34D399]" aria-hidden="true" />
                <User className="h-4 w-4 sm:hidden" aria-hidden="true" />
                <span className="hidden sm:inline">@{user?.username ?? "researcher"}</span>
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
            className="pointer-events-none absolute top-0 right-4 left-4 h-[2px] rounded-full bg-gradient-to-r from-[#606060] via-[#9c9c9c] to-[#1B7F5C] opacity-0 sm:right-6 sm:left-6 lg:right-8 lg:left-8"
          />
          <div className="studio-route" key={location.pathname}><Outlet /></div>
        </main>
      </div>
      <CommandPalette open={commandOpen} onClose={() => setCommandOpen(false)} />
    </div>
  );
}
