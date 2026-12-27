// Button.tsx - Renders accessible primary, secondary, and destructive buttons with phone touch targets.
import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "secondary" | "danger";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  busy?: boolean;
}

const VARIANT_CLASSES: Record<Variant, string> = {
  primary: "bg-accent text-surface border border-accent hover:opacity-95",
  secondary: "bg-surface text-ink border border-control hover:bg-canvas",
  danger: "bg-danger text-surface border border-danger hover:opacity-95",
};

export function Button({
  variant = "secondary",
  busy = false,
  disabled,
  className = "",
  children,
  type = "button",
  ...rest
}: ButtonProps) {
  return (
    <button
      type={type}
      disabled={disabled || busy}
      aria-busy={busy || undefined}
      className={`inline-flex min-h-[44px] md:min-h-[36px] items-center justify-center rounded-[6px] px-4 text-sm font-medium transition-opacity disabled:cursor-not-allowed disabled:opacity-60 ${VARIANT_CLASSES[variant]} ${className}`}
      {...rest}
    >
      {children}
    </button>
  );
}
