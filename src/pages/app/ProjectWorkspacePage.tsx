import { RunStatus } from "@/components/workspace/RunStatus";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Play, Save } from "@/components/icons";
import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Button } from "@/components/ui/Button";
import { FormField, inputClassName } from "@/components/ui/FormField";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { EMPTY_PICO, PicoEditorCard } from "@/components/workspace/PicoEditorCard";
import type { PicoBreakdown, ResearchProjectDocument } from "@/lib/api/contracts";
import { workspacesApi } from "@/lib/api/workspaces";

export function ProjectWorkspacePage() {
  const { projectId = "" } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const projectQuery = useQuery({
    queryKey: ["project", projectId],
    queryFn: ({ signal }) => workspacesApi.getProject(projectId, signal),
    enabled: Boolean(projectId),
    initialData: () => queryClient.getQueryData<ResearchProjectDocument[]>(["projects"])?.find(project => project._id === projectId),
    initialDataUpdatedAt: () => queryClient.getQueryState(["projects"])?.dataUpdatedAt,
  });

  const runsQuery = useQuery({
    queryKey: ["research-runs"],
    queryFn: ({ signal }) => workspacesApi.listRuns(signal),
  });

  const [question, setQuestion] = useState("");
  const [pico, setPico] = useState<PicoBreakdown>(EMPTY_PICO);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);

  useEffect(() => {
    if (projectQuery.data) {
      setQuestion(projectQuery.data.research_question);
      setPico(projectQuery.data.pico);
    }
  }, [projectQuery.data]);

  const updateMutation = useMutation({
    mutationFn: () =>
      workspacesApi.updateProject(projectId, {
        research_question: question.trim(),
        pico,
      }),
    onSuccess: (updated) => {
      setSavedNotice("Project PICO and research question saved.");
      queryClient.setQueryData(["project", projectId], updated);
      void queryClient.invalidateQueries({ queryKey: ["projects"] });
    },
  });

  const runMutation = useMutation({
    mutationFn: () =>
      workspacesApi.createRun({
        project_id: projectId,
        question: question.trim() || projectQuery.data?.title || "LLM inference comparison",
        pico,
      }),
    onSuccess: (run) => {
      queryClient.setQueryData(["research-run", run._id], run);
      void queryClient.invalidateQueries({ queryKey: ["research-runs"] });
      navigate(`/app/research/${run._id}`);
    },
  });

  if (projectQuery.isLoading) {
    return <CardSkeleton />;
  }

  const project = projectQuery.data;
  if (!project) {
    return (
      <div className="rounded-xl border border-[#B91C1C]/25 bg-white p-6">
        <p className="font-sans text-sm font-semibold text-[#991B1B]">Project not found</p>
        <Link to="/app/projects" className="mt-2 inline-block font-sans text-xs text-[#606060] hover:underline">
          ← Back to Projects
        </Link>
      </div>
    );
  }

  const projectRuns = (runsQuery.data ?? []).filter((r) => r.project_id === project._id);

  return (
    <div className="space-y-6">
      <Link
        to="/app/projects"
        className="inline-flex items-center gap-1.5 font-sans text-xs font-medium text-[#464646] hover:text-[#131313]"
      >
        <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
        <span>All Projects</span>
      </Link>

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="font-sans text-2xl font-semibold tracking-[-0.025em] text-[#131313]">
            {project.title}
          </h1>
          {project.description ? (
            <p className="mt-1 font-sans text-sm text-[#565656]">{project.description}</p>
          ) : null}
        </div>

        <div className="flex flex-wrap gap-2">
          <Button
            type="button"
            variant="secondary"
            size="md"
            loading={updateMutation.isPending}
            leftIcon={<Save className="h-4 w-4" />}
            onClick={() => updateMutation.mutate()}
          >
            Save PICO
          </Button>
          <Button
            type="button"
            variant="cobalt"
            size="md"
            loading={runMutation.isPending}
            leftIcon={<Play className="h-4 w-4" />}
            onClick={() => runMutation.mutate()}
          >
            Run Project Synthesis
          </Button>
        </div>
      </div>

      {savedNotice ? (
        <p
          role="status"
          className="rounded-lg border border-[#1B7F5C]/30 bg-[#ECFDF5] px-4 py-2 font-sans text-xs text-[#146448]"
        >
          {savedNotice}
        </p>
      ) : null}

      <div className="rounded-xl border border-[#131313]/12 bg-white p-5">
        <FormField label="Active Research Question">
          {(a11y) => (
            <input
              {...a11y}
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              className={inputClassName("light")}
            />
          )}
        </FormField>
      </div>

      <PicoEditorCard question={question} pico={pico} onChange={setPico} />

      <section className="space-y-3">
        <h2 className="font-sans text-base font-semibold text-[#131313]">
          Project Synthesis Runs ({projectRuns.length})
        </h2>
        {projectRuns.length === 0 ? (
          <p className="rounded-xl border border-dashed border-[#131313]/20 bg-white p-6 text-center font-sans text-xs text-[#626262]">
            No runs launched inside this project yet. Click <strong>Run Project Synthesis</strong>.
          </p>
        ) : (
          <ul className="space-y-2.5">
            {projectRuns.map((run) => (
              <li
                key={run._id}
                className="flex items-center justify-between rounded-xl border border-[#131313]/12 bg-white px-4 py-3"
              >
                <div>
                  <Link
                    to={`/app/research/${run._id}`}
                    className="font-sans text-sm font-medium text-[#131313] hover:text-[#606060]"
                  >
                    {run.question}
                  </Link>
                  <p className="font-mono text-[11px] text-[#626262]">
                    {run.evidence_record_ids.length} records ·{" "}
                    {new Date(run.created_at).toLocaleString()}
                  </p>
                </div>
                <RunStatus status={run.status} />
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
