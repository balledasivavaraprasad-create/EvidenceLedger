import { render, screen, within } from "@testing-library/react";
import { expect, test } from "vitest";
import { ArchiveAnalyticsChart } from "@/components/workspace/ArchiveAnalyticsChart";

test("keeps failed and insufficient-evidence outcomes distinct from active research", () => {
  render(<ArchiveAnalyticsChart runs={[
    { status: "failed" }, { status: "insufficient_evidence" },
    { status: "partially_completed" }, { status: "running" }, { status: "completed" },
  ]} />);
  for (const label of ["Failed", "Insufficient evidence", "Partial", "Queued / Running", "Completed"]) {
    const row = screen.getByText(label).parentElement!;
    expect(within(row).getByText("1")).toBeInTheDocument();
  }
});
