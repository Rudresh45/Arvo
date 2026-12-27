// MoneyText.tsx - Displays right-aligned tabular INR currency or quantity strings without float math.
import { formatInr, formatQty } from "@/lib/formatting/money";

interface MoneyTextProps {
  value: string | null | undefined;
  kind?: "inr" | "qty";
  className?: string;
}

export function MoneyText({ value, kind = "inr", className = "" }: MoneyTextProps) {
  const formatted = kind === "inr" ? formatInr(value) : formatQty(value);
  return <span className={`tabular-nums text-right ${className}`}>{formatted}</span>;
}
