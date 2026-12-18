import { ShieldCheck } from "@/components/icons";
import { Link } from "react-router-dom";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { useAuth } from "@/lib/auth/AuthContext";

export function ProfilePage() {
  const { user } = useAuth();

  if (!user) return null;

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <p className="font-mono text-[11px] font-medium tracking-[0.14em] text-[#606060] uppercase">
          Researcher Identity
        </p>
        <h1 className="mt-1 font-sans text-2xl font-semibold tracking-[-0.025em] text-[#131313]">
          {user.full_name}
        </h1>
        <p className="font-mono text-sm text-[#565656]">@{user.username ?? "pending"}</p>
      </div>

      <section className="rounded-2xl border border-[#131313]/12 bg-white p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#131313]/8 pb-4">
          <div className="flex items-center gap-2">
            <StatusBadge tone="cobalt">{user.role}</StatusBadge>
            <StatusBadge tone={user.email_verified ? "jade" : "amber"}>
              {user.email_verified ? "Email verified" : "Verification pending"}
            </StatusBadge>
            <StatusBadge tone={user.totp_enabled ? "jade" : "neutral"}>
              {user.totp_enabled ? "2FA enabled" : "2FA inactive"}
            </StatusBadge>
          </div>
          {user.google_linked ? <StatusBadge tone="obsidian">Google Linked</StatusBadge> : null}
        </div>

        <dl className="grid grid-cols-1 gap-4 font-sans text-sm sm:grid-cols-2">
          <div>
            <dt className="font-mono text-[11px] text-[#727272] uppercase">Email address</dt>
            <dd className="mt-1 font-medium text-[#131313]">{user.email}</dd>
          </div>
          <div>
            <dt className="font-mono text-[11px] text-[#727272] uppercase">Unique handle</dt>
            <dd className="mt-1 font-mono text-[#131313]">@{user.username ?? "unset"}</dd>
          </div>
          <div>
            <dt className="font-mono text-[11px] text-[#727272] uppercase">Member since</dt>
            <dd className="mt-1 font-mono text-xs text-[#464646]">
              {new Date(user.created_at).toLocaleDateString()}
            </dd>
          </div>
          <div>
            <dt className="font-mono text-[11px] text-[#727272] uppercase">Audit identity ID</dt>
            <dd className="mt-1 font-mono text-xs text-[#464646]">{user.id}</dd>
          </div>
        </dl>

        <div className="flex flex-wrap gap-3 border-t border-[#131313]/8 pt-4">
          <Link
            to="/app/settings"
            className="inline-flex min-h-[40px] items-center rounded-lg border border-[#131313]/16 bg-[#FAF9F5] px-4 font-sans text-xs font-medium text-[#131313] hover:border-[#606060]"
          >
            Edit Name &amp; Account
          </Link>
          <Link
            to="/app/settings/security"
            className="inline-flex min-h-[40px] items-center gap-1.5 rounded-lg bg-[#131313] px-4 font-sans text-xs font-medium text-[#F4F2ED] hover:bg-[#272727]"
          >
            <ShieldCheck className="h-3.5 w-3.5 text-[#9c9c9c]" aria-hidden="true" />
            <span>Manage 2FA &amp; Sessions</span>
          </Link>
        </div>
      </section>
    </div>
  );
}
