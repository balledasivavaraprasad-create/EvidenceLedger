interface CitationPreviewProps {
  title: string;
  location: string;
  passage: string;
}

/** The API's explicit citation passage stays beside its trigger, at every viewport edge. */
export function CitationPreview({ title, location, passage }: CitationPreviewProps) {
  return (
    <details className="citation-preview citation-inline">
      <summary>Read supporting passage</summary>
      <div className="citation-inline-source">
        <h4>{title}</h4>
        <p>{location}</p>
        <blockquote>{passage}</blockquote>
      </div>
    </details>
  );
}
