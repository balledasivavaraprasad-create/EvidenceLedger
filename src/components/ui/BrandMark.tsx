/** Original EvidenceLedger folio image, shared by public, auth and workspace surfaces. */
export function BrandMark({ size = 32, className = "" }: { size?: number; className?: string }) {
  return <img className={"ledger-brand-mark " + className} src="/images/brand/evidenceledger-mark.webp" width={size} height={size} alt="" aria-hidden="true" decoding="async" />;
}
