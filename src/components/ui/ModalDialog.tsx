import { X } from "lucide-react";
import { useEffect, useId, useRef, type ReactNode } from "react";

export interface ModalDialogProps {
  open: boolean;
  onClose: () => void;
  title: string;
  subtitle?: string;
  surface?: "light" | "obsidian";
  children: ReactNode;
  presentation?: "modal" | "drawer";
}

export function ModalDialog({
  open,
  onClose,
  title,
  subtitle,
  surface = "light",
  presentation = "modal",
  children,
}: ModalDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  const isObsidian = surface === "obsidian";

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    if (open) {
      if (!dialog.open) {
        if (typeof dialog.showModal === "function") {
          dialog.showModal();
        } else {
          dialog.setAttribute("open", "true");
        }
      }
    } else if (dialog.open) {
      if (typeof dialog.close === "function") {
        dialog.close();
      } else {
        dialog.removeAttribute("open");
      }
    }
  }, [open]);

  if (!open) return null;

  return (
    <dialog
      ref={dialogRef}
      data-surface={surface}
      data-presentation={presentation}
      aria-labelledby={titleId}
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      onClick={(e) => {
        if (e.target === dialogRef.current) {
          onClose();
        }
      }}
      className="el-modal"
    >
      <div
        className={`flex items-start justify-between gap-4 border-b px-6 py-4 ${
          isObsidian ? "border-white/10" : "border-[#131313]/10"
        }`}
      >
        <div>
          <h2 id={titleId} className="font-sans text-base font-semibold tracking-[-0.015em]">
            {title}
          </h2>
          {subtitle ? (
            <p
              className={`mt-0.5 font-sans text-xs ${
                isObsidian ? "text-[#a5a5a5]" : "text-[#626262]"
              }`}
            >
              {subtitle}
            </p>
          ) : null}
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close modal"
          className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 ${
            isObsidian
              ? "text-[#b0b0b0] hover:bg-white/10 hover:text-white focus-visible:outline-[#9c9c9c]"
              : "text-[#565656] hover:bg-[#131313]/8 hover:text-[#131313] focus-visible:outline-[#606060]"
          }`}
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>
      <div className="max-h-[78dvh] overflow-y-auto px-6 py-5">{children}</div>
    </dialog>
  );
}
