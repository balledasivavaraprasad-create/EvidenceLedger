import { useId, useState } from "react";
import { X } from "@/components/icons";

interface CitationPreviewProps {
  title: string;
  location: string;
  passage: string;
}

/** A preview of the passage explicitly attached to this citation by the API. */
export function CitationPreview({ title, location, passage }: CitationPreviewProps) {
  const id = useId();
  const [open, setOpen] = useState(false);
  if (typeof HTMLElement === "undefined" || !("showPopover" in HTMLElement.prototype)) {
    return <details className="citation-preview"><summary>Read supporting passage</summary><h4>{title}</h4><p>{location}</p><blockquote>{passage}</blockquote></details>;
  }
  return (
    <div className="citation-preview-trigger">
      <button type="button" popoverTarget={id} aria-expanded={open}>
        Read supporting passage
      </button>
      <div
        id={id}
        popover="auto"
        data-material
        className="citation-popover studio-glass"
        onToggle={(event) => setOpen(event.newState === "open")}
        aria-label={"Supporting passage from " + title}
      >
        <div className="citation-popover-heading">
          <div><h4>{title}</h4><p>{location}</p></div>
          <button type="button" popoverTarget={id} popoverTargetAction="hide" aria-label="Close supporting passage"><X size={18} aria-hidden="true" /></button>
        </div>
        <blockquote className="t-panel-slide" data-open={open}>{passage}</blockquote>
      </div>
    </div>
  );
}
