import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FolderKanban, Plus } from "@/components/icons";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/Button";
import { FormField, inputClassName } from "@/components/ui/FormField";
import { ModalDialog } from "@/components/ui/ModalDialog";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EMPTY_PICO, PicoEditorCard } from "@/components/workspace/PicoEditorCard";
import { ApiClientError } from "@/lib/api/client";
import type { PicoBreakdown } from "@/lib/api/contracts";
import { workspacesApi } from "@/lib/api/workspaces";

export function ProjectsPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [createOpen, setCreateOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [question, setQuestion] = useState("");
  const [pico, setPico] = useState<PicoBreakdown>(EMPTY_PICO);
  const [error, setError] = useState<string | null>(null);

  const projectsQuery = useQuery({
    queryKey: ["projects"],
    queryFn: ({ signal }) => workspacesApi.listProjects(signal),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      workspacesApi.createProject({
        title: title.trim(),
        description: description.trim(),
        research_question: question.trim(),
        pico,
      }),
    onSuccess: (created) => {
      queryClient.setQueryData(["project", created._id], created);
      setCreateOpen(false);
      setTitle("");
      setDescription("");
      setQuestion("");
      setPico(EMPTY_PICO);
      void queryClient.invalidateQueries({ queryKey: ["projects"] });
      navigate(`/app/projects/${created._id}`);
    },
    onError: (err) => {
      setError(err instanceof ApiClientError ? err.detail : "Could not create project.");
    },
  });

  const projects = projectsQuery.data ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] font-medium tracking-[0.14em] text-[#606060] uppercase">
            Workspaces
          </p>
          <h1 className="mt-1 font-sans text-2xl font-semibold tracking-[-0.025em] text-[#131313]">
            Research Projects
          </h1>
          <p className="mt-1 font-sans text-sm text-[#565656]">
            Organize structured research questions, attached papers, and tracked synthesis runs.
          </p>
        </div>

        <Button
          type="button"
          variant="cobalt"
          size="md"
          leftIcon={<Plus className="h-4 w-4" />}
          onClick={() => setCreateOpen(true)}
        >
          New Project
        </Button>
      </div>

      {projectsQuery.isLoading ? (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <CardSkeleton />
          <CardSkeleton />
        </div>
      ) : projects.length === 0 ? (
        <div className="rounded-xl border border-dashed border-[#131313]/20 bg-white p-10 text-center">
          <FolderKanban className="mx-auto h-8 w-8 text-[#868686]" aria-hidden="true" />
          <h2 className="mt-3 font-sans text-base font-semibold text-[#131313]">
            Create your first research project
          </h2>
          <p className="mx-auto mt-1 max-w-md font-sans text-xs text-[#626262]">
            Group related inference efficiency studies, refine PICO parameters, and compare metrics
            under consistent hardware envelopes.
          </p>
          <div className="mt-4">
            <Button type="button" variant="primary" size="md" onClick={() => setCreateOpen(true)}>
              Create Project
            </Button>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {projects.map((proj) => (
            <article
              key={proj._id}
              className="rounded-xl border border-[#131313]/12 bg-white p-5 transition-colors hover:border-[#606060]/45"
            >
              <div className="flex items-start justify-between gap-2">
                <h2 className="font-sans text-base font-semibold text-[#131313]">
                  <Link to={`/app/projects/${proj._id}`} className="hover:text-[#606060]">
                    {proj.title}
                  </Link>
                </h2>
                <StatusBadge tone="cobalt">{proj.paper_ids.length} papers</StatusBadge>
              </div>
              {proj.description ? (
                <p className="mt-1.5 font-sans text-xs text-[#565656]">{proj.description}</p>
              ) : null}
              {proj.research_question ? (
                <p className="mt-3 rounded-lg bg-[#FAF9F5] px-3 py-2 font-mono text-[11px] text-[#464646]">
                  Q: {proj.research_question}
                </p>
              ) : null}
              <div className="mt-4 flex items-center justify-between border-t border-[#131313]/8 pt-3 font-mono text-[11px] text-[#626262]">
                <span>{proj.evidence_record_ids.length} linked records</span>
                <Link
                  to={`/app/projects/${proj._id}`}
                  className="font-sans text-xs font-medium text-[#606060] hover:underline"
                >
                  Open workspace →
                </Link>
              </div>
            </article>
          ))}
        </div>
      )}

      <ModalDialog
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="New Research Project"
        subtitle="Scoped privately to your authenticated EvidenceLedger account."
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (!title.trim()) {
              setError("Project title is required.");
              return;
            }
            setError(null);
            createMutation.mutate();
          }}
          className="space-y-4"
        >
          {error ? (
            <p role="alert" className="font-sans text-xs text-[#B91C1C]">
              {error}
            </p>
          ) : null}

          <FormField label="Project title" required>
            {(a11y) => (
              <input
                {...a11y}
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., H100 Speculative Decoding Audit"
                className={inputClassName("light")}
              />
            )}
          </FormField>

          <FormField label="Description">
            {(a11y) => (
              <textarea
                {...a11y}
                rows={2}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Scope, hardware target, and comparison protocol"
                className={inputClassName("light")}
              />
            )}
          </FormField>

          <FormField label="Primary research question">
            {(a11y) => (
              <input
                {...a11y}
                type="text"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="How does speculative decoding impact TPOT on Llama-3 70B?"
                className={inputClassName("light")}
              />
            )}
          </FormField>

          <PicoEditorCard question={question} pico={pico} onChange={setPico} />

          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="secondary" onClick={() => setCreateOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="cobalt" loading={createMutation.isPending}>
              Create Project
            </Button>
          </div>
        </form>
      </ModalDialog>
    </div>
  );
}
