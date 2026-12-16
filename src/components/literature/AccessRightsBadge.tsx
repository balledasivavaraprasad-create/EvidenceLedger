import { StatusBadge } from "@/components/ui/StatusBadge";
import type { AccessStatus } from "@/lib/api/contracts";

export function AccessRightsBadge({ status }: { status: AccessStatus }) {
  switch (status) {
    case "open_access":
      return <StatusBadge tone="jade">Open Access</StatusBadge>;
    case "repository_copy_available":
      return <StatusBadge tone="cobalt">Repository Copy</StatusBadge>;
    case "licensed_access":
      return <StatusBadge tone="amber">Licensed Access</StatusBadge>;
    case "abstract_only":
      return <StatusBadge tone="amber">Abstract Only</StatusBadge>;
    case "restricted":
      return <StatusBadge tone="crimson">Restricted</StatusBadge>;
    case "unavailable":
      return <StatusBadge tone="crimson">Unavailable</StatusBadge>;
    default:
      return <StatusBadge tone="neutral">Rights Unknown</StatusBadge>;
  }
}
