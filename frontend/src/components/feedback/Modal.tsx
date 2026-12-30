// Modal.tsx - Renders an accessible centered dialog or right slide-over drawer with transitions.
"use client";

import { useEffect, type ReactNode } from "react";
import { IconX } from "@/components/ui/Icons";

interface ModalProps {
  open: boolean;
  title: string;
  description?: string;
  onClose: () => void;
  size?: "md" | "lg" | "xl";
  variant?: "dialog" | "drawer";
  children: ReactNode;
}

const SIZE_CLASSES = {
  md: "max-w-lg",
  lg: "max-w-2xl",
  xl: "max-w-4xl",
};

export function Modal({
  open,
  title,
  description,
  onClose,
  size = "md",
  variant = "dialog",
  children,
}: ModalProps) {
  useEffect(() => {
    if (!open) {
      return;
    }
    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
      }
    }
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [open, onClose]);

  if (!open) {
    return null;
  }

  if (variant === "drawer") {
    return (
      <div className="animate-fade-in fixed inset-0 z-50 flex justify-end bg-ink/35">
        <div
          role="dialog"
          aria-modal="true"
          aria-label={title}
          className={`flex h-full w-full ${SIZE_CLASSES[size]} flex-col border-l border-line bg-surface shadow-lg`}
        >
          <div className="flex items-start justify-between gap-4 border-b border-line px-5 py-4">
            <div className="min-w-0">
              <h2 className="truncate text-base font-semibold text-ink">{title}</h2>
              {description ? <p className="mt-0.5 text-xs text-muted">{description}</p> : null}
            </div>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close"
              className="rounded-[6px] p-1.5 text-muted hover:bg-subtle hover:text-ink"
            >
              <IconX />
            </button>
          </div>
          <div className="flex-1 overflow-y-auto px-5 py-4">{children}</div>
        </div>
      </div>
    );
  }

  return (
    <div className="animate-fade-in fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-ink/35 p-4">
      <div
        role="dialog"
        aria-modal="true"
        aria-label={title}
        className={`animate-slide-up flex max-h-[90vh] w-full ${SIZE_CLASSES[size]} flex-col rounded-[8px] border border-line bg-surface shadow-lg`}
      >
        <div className="flex items-start justify-between gap-4 border-b border-line px-5 py-4">
          <div className="min-w-0">
            <h2 className="text-base font-semibold text-ink">{title}</h2>
            {description ? <p className="mt-0.5 text-xs text-muted">{description}</p> : null}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close"
            className="rounded-[6px] p-1.5 text-muted hover:bg-subtle hover:text-ink"
          >
            <IconX />
          </button>
        </div>
        <div className="flex-1 overflow-y-auto px-5 py-4">{children}</div>
      </div>
    </div>
  );
}
