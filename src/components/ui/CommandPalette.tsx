import { routeLoaderFor } from "@/lib/navigation/routes";
import { Kbd } from "@/components/vendor/arc/kbd";
import {
  Brain,
  Compass,
  FolderKanban,
  GitCompare,
  Globe,
  History,
  Search,
  Settings,
  Shield,
  User,
  X,
} from "@/components/icons";
import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

interface CommandItem {
  id: string;
  label: string;
  hint: string;
  to: string;
  icon: typeof Compass;
  keywords: string;
}

const COMMAND_ITEMS: CommandItem[] = [
  {
    id: "dashboard",
    label: "Start New Research",
    hint: "Dashboard",
    to: "/app",
    icon: Compass,
    keywords: "home dashboard ask question pico synthesis",
  },
  {
    id: "search",
    label: "Search & Discover Literature",
    hint: "7 Providers",
    to: "/app/search",
    icon: Search,
    keywords: "papers openalex crossref pubmed arxiv semantic scholar",
  },
  {
    id: "projects",
    label: "Open Research Projects",
    hint: "Workspaces",
    to: "/app/projects",
    icon: FolderKanban,
    keywords: "projects folders workspaces",
  },
  {
    id: "evidence",
    label: "Evidence & Condition Frontier",
    hint: "Comparability",
    to: "/app/evidence",
    icon: GitCompare,
    keywords: "pareto compare conditions hardware watchlists",
  },
  {
    id: "history",
    label: "Research History & Archive",
    hint: "Runs",
    to: "/app/history",
    icon: History,
    keywords: "history past runs archive resume",
  },
  {
    id: "memory",
    label: "Memory & Continuity",
    hint: "Preferences",
    to: "/app/memory",
    icon: Brain,
    keywords: "mem0 personal memory consent delete",
  },
  {
    id: "security",
    label: "Security & Two-Factor Auth",
    hint: "2FA & Sessions",
    to: "/app/settings/security",
    icon: Shield,
    keywords: "2fa totp password security sessions",
  },
  {
    id: "settings",
    label: "Account Settings",
    hint: "Preferences",
    to: "/app/settings",
    icon: Settings,
    keywords: "account email settings",
  },
  {
    id: "profile",
    label: "Researcher Profile",
    hint: "Identity",
    to: "/app/profile",
    icon: User,
    keywords: "profile handle username",
  },
  {
    id: "public",
    label: "Open Public Folio",
    hint: "Landing Page",
    to: "/",
    icon: Globe,
    keywords: "landing public archive home",
  },
];

interface CommandPaletteProps {
  open: boolean;
  onClose: () => void;
}

export function CommandPalette({ open, onClose }: CommandPaletteProps) {
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);
  const dialogRef = useRef<HTMLDialogElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return COMMAND_ITEMS;
    return COMMAND_ITEMS.filter(
      (item) =>
        item.label.toLowerCase().includes(q) ||
        item.hint.toLowerCase().includes(q) ||
        item.keywords.includes(q),
    );
  }, [query]);

  useEffect(() => {
    if (!open) { dialogRef.current?.close(); return; }
    setQuery("");
    setActiveIndex(0);
    const previous = document.activeElement as HTMLElement | null;
    dialogRef.current?.showModal();
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const id = window.setTimeout(() => inputRef.current?.focus(), 20);
    return () => {
      window.clearTimeout(id);
      document.body.style.overflow = overflow;
      previous?.focus();
    };
  }, [open]);

  useEffect(() => {
    if (activeIndex >= filtered.length) {
      setActiveIndex(0);
    }
  }, [filtered.length, activeIndex]);

  useEffect(() => {
    if (open) dialogRef.current?.querySelectorAll("li button")[activeIndex]?.scrollIntoView?.({ block: "nearest" });
  }, [activeIndex, open]);


  useEffect(() => {
    const destination = filtered[activeIndex]?.to;
    if (!open || !destination) return;
    const timer = window.setTimeout(() => {
      void routeLoaderFor(destination)?.load().catch(() => undefined);
    }, 80);
    return () => window.clearTimeout(timer);
  }, [open, filtered, activeIndex]);

  const selectItem = (item: CommandItem) => {
    onClose();
    navigate(item.to);
  };

  return (
    <dialog ref={dialogRef}
      className="command-dialog"
      onCancel={(event) => { event.preventDefault(); onClose(); }}
      role="dialog"
      aria-modal="true"
      aria-label="Workspace command palette"
      onClick={(event) => { if (event.target === dialogRef.current) onClose(); }}
    >
      <div
        data-open={open} data-material className="t-panel-slide studio-glass w-full max-w-lg overflow-hidden rounded-2xl border border-[#D9D7D0] bg-[#FCFBF8] shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-3 border-b border-[#D9D7D0] px-4 py-3">
          <Search className="h-4 w-4 shrink-0 text-[#555555]" aria-hidden="true" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.nativeEvent.isComposing) return;
              if (e.key === "Escape") {
                e.preventDefault();
                onClose();
              } else if (e.key === "ArrowDown") {
                e.preventDefault();
                setActiveIndex((prev) => (filtered.length ? (prev + 1) % filtered.length : 0));
              } else if (e.key === "ArrowUp") {
                e.preventDefault();
                setActiveIndex((prev) =>
                  filtered.length ? (prev - 1 + filtered.length) % filtered.length : 0,
                );
              } else if (e.key === "Enter" && filtered[activeIndex]) {
                e.preventDefault();
                selectItem(filtered[activeIndex]);
              }
            }}
            placeholder="Search commands…"
            aria-label="Filter commands"
            className="w-full bg-transparent font-sans text-sm text-[#171717] placeholder:text-[#585858] focus:outline-none"
          />
          <button
            type="button"
            onClick={onClose}
            aria-label="Close command palette"
            className="rounded-md p-1 text-[#585858] hover:bg-[#ECEAE4] hover:text-[#171717]"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <ul aria-label="Available commands" className="max-h-80 overflow-y-auto p-2">
          {filtered.length === 0 ? (
            <li className="px-3 py-6 text-center font-sans text-xs text-[#585858]">
              No matching commands.
            </li>
          ) : (
            filtered.map((item, idx) => {
              const Icon = item.icon;
              const isSelected = idx === activeIndex;
              return (
                <li key={item.id}>
                  <button
                    type="button"
                    onMouseEnter={() => setActiveIndex(idx)}
                    onFocus={() => setActiveIndex(idx)}
                    onClick={() => selectItem(item)}
                    className={`flex w-full items-center justify-between rounded-xl px-3 py-2.5 text-left transition-colors ${
                      isSelected
                        ? "bg-[#555555] text-[#FCFBF8]"
                        : "text-[#171717] hover:bg-[#ECEAE4]"
                    }`}
                  >
                    <span className="flex items-center gap-3">
                      <Icon
                        className={`h-4 w-4 ${isSelected ? "text-[#FCFBF8]" : "text-[#555555]"}`}
                        aria-hidden="true"
                      />
                      <span className="font-sans text-sm font-medium">{item.label}</span>
                    </span>
                    <span
                      className={`hidden sm:inline font-mono text-[11px] ${
                        isSelected ? "text-[#FCFBF8]/85" : "text-[#585858]"
                      }`}
                    >
                      {item.hint}
                    </span>
                  </button>
                </li>
              );
            })
          )}
        </ul>

        <div className="flex items-center justify-between border-t border-[#D9D7D0] bg-[#F5F3EE] px-4 py-2 font-mono text-[10px] text-[#585858]">
          <span>↑↓ Navigate · ↵ Open</span>
          <Kbd keys="esc" size="sm" listen />
        </div>
      </div>
    </dialog>
  );
}
