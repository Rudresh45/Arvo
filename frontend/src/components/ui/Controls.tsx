// Controls.tsx - Provides standardized Input, Select, Textarea, and DatePicker form controls.
import type { InputHTMLAttributes, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";

const BASE_CONTROL =
  "w-full rounded-[6px] border border-control bg-surface px-3 text-ink placeholder:text-muted/70 transition-colors duration-150 hover:border-control-strong focus:border-accent disabled:cursor-not-allowed disabled:bg-subtle disabled:text-muted";

export function Input({ className = "", ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={`min-h-[42px] md:min-h-[36px] ${BASE_CONTROL} ${className}`} {...props} />;
}

export function DatePicker({ className = "", ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return <input type="date" className={`min-h-[42px] md:min-h-[36px] tabular-nums ${BASE_CONTROL} ${className}`} {...props} />;
}

export function Select({ className = "", children, ...props }: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select className={`min-h-[42px] md:min-h-[36px] ${BASE_CONTROL} ${className}`} {...props}>
      {children}
    </select>
  );
}

export function Textarea({ className = "", rows = 3, ...props }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea rows={rows} className={`py-2 ${BASE_CONTROL} ${className}`} {...props} />;
}
