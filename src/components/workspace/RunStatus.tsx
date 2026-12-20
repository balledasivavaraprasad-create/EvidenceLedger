import type { ResearchRunStatus } from "@/lib/api/contracts";

const LABELS: Record<ResearchRunStatus, string> = {
  waiting: "Waiting", understanding_query: "Reading question", searching_literature: "Searching literature", ranking_papers: "Ranking papers", resolving_access: "Checking access", retrieving_documents: "Retrieving papers", processing_documents: "Processing papers", retrieving_evidence: "Retrieving evidence", generating_synthesis: "Writing synthesis", verifying_citations: "Checking citations", insufficient_evidence: "Insufficient evidence",
  queued: "Queued", running: "Running", completed: "Completed",
  partially_completed: "Partially completed", failed: "Failed", cancelled: "Cancelled",
};

/** Text carries the state; colour is a secondary cue, never a certification seal. */
export function RunStatus({ status }: { status: ResearchRunStatus }) {
  return <span className="run-status" data-status={status}>{LABELS[status]}</span>;
}
