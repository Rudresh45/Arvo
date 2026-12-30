// Button.tsx - Renders enterprise primary, secondary, ghost, and destructive buttons with pressed states.
import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "secondary" | "ghost" | "danger";
type Size = "sm" | "md";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  busy?: boolean;
}

const VARIANT_CLASSES: Record<Variant, string> = {
  primary: "bg-accent text-surface border border-accent hover:bg-accent-hover active:translate-y-px",
  secondary: "bg-surface text-ink border border-control hover:bg-subtle hover:border-control-strong active:translate-y-px",
  ghost: "bg-transparent text-ink border border-transparent hover:bg-subtle active:translate-y-px",
  danger: "bg-danger text-surface border border-danger hover:opacity-95 active:translate-y-px",
};

const SIZE_CLASSES: Record<Size, string> = {
  sm: "min-h-[36px] md:min-h-[30px] px-2.5 text-xs",
  md: "min-h-[42px] md:min-h-[36px] px-3.5 text-sm",
};

export function Button({
  variant = "secondary",
  size = "md",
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
      className={`inline-flex items-center justify-center gap-1.5 rounded-[6px] font-medium whitespace-nowrap transition-all duration-150 disabled:cursor-not-allowed disabled:opacity-55 ${SIZE_CLASSES[size]} ${VARIANT_CLASSES[variant]} ${className}`}
      {...rest}
    >
      {children}
    </button>
  );
}
