// Toast.tsx - Provides lightweight accessible toast notifications for save and error feedback.
"use client";

import { createContext, useCallback, useContext, useState, type ReactNode } from "react";
import { IconAlertCircle, IconCheckCircle, IconInfo, IconX } from "@/components/ui/Icons";

type ToastTone = "success" | "warning" | "error" | "info";

interface ToastItem {
  id: number;
  tone: ToastTone;
  title: string;
  description?: string;
}

interface ToastContextValue {
  notify: (toast: Omit<ToastItem, "id">) => void;
}

const ToastContext = createContext<ToastContextValue>({ notify: () => {} });

export function useToast(): ToastContextValue {
  return useContext(ToastContext);
}

const TONE_CLASSES: Record<ToastTone, string> = {
  success: "border-success/40 bg-surface text-ink",
  warning: "border-warning/40 bg-surface text-ink",
  error: "border-danger/40 bg-surface text-ink",
  info: "border-info/40 bg-surface text-ink",
};

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);

  const dismiss = useCallback((id: number) => {
    setItems((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const notify = useCallback((toast: Omit<ToastItem, "id">) => {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    setItems((prev) => [...prev.slice(-3), { ...toast, id }]);
    setTimeout(() => dismiss(id), 4500);
  }, [dismiss]);

  return (
    <ToastContext.Provider value={{ notify }}>
      {children}
      <div
        aria-live="polite"
        aria-label="Notifications"
        className="pointer-events-none fixed right-4 bottom-20 z-[60] flex w-[calc(100vw-2rem)] max-w-sm flex-col gap-2 md:bottom-4"
      >
        {items.map((item) => (
          <div
            key={item.id}
            role="status"
            className={`animate-slide-up pointer-events-auto flex items-start gap-2.5 rounded-[8px] border px-3.5 py-3 shadow-md ${TONE_CLASSES[item.tone]}`}
          >
            {item.tone === "success" ? (
              <IconCheckCircle className="mt-0.5 h-4 w-4 text-success" />
            ) : item.tone === "warning" ? (
              <IconAlertCircle className="mt-0.5 h-4 w-4 text-warning" />
            ) : item.tone === "error" ? (
              <IconAlertCircle className="mt-0.5 h-4 w-4 text-danger" />
            ) : (
              <IconInfo className="mt-0.5 h-4 w-4 text-info" />
            )}
            <div className="min-w-0 flex-1">
              <p className="text-sm font-medium text-ink">{item.title}</p>
              {item.description ? <p className="mt-0.5 text-xs text-muted">{item.description}</p> : null}
            </div>
            <button
              type="button"
              onClick={() => dismiss(item.id)}
              aria-label="Dismiss"
              className="rounded-[6px] p-0.5 text-muted hover:bg-subtle hover:text-ink"
            >
              <IconX className="h-3.5 w-3.5" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}
