// money.ts - Formats API decimal strings as Indian INR currency and tabular quantities without floats.
function groupIndianDigits(integerPart: string): string {
  const digits = integerPart.replace(/^0+(?=\d)/, "") || "0";
  if (digits.length <= 3) {
    return digits;
  }
  const lastThree = digits.slice(-3);
  const rest = digits.slice(0, -3);
  const grouped = rest.replace(/\B(?=(\d{2})+(?!\d))/g, ",");
  return `${grouped},${lastThree}`;
}

export function formatInr(value: string | null | undefined): string {
  if (value === null || value === undefined || value.trim() === "") {
    return "₹0.00";
  }
  const trimmed = value.trim();
  const match = /^(-)?(\d+)(?:\.(\d+))?$/.exec(trimmed);
  if (!match) {
    return trimmed;
  }
  const sign = match[1] ? "-" : "";
  const intPart = groupIndianDigits(match[2] ?? "0");
  const rawFrac = match[3] ?? "";
  const fracPart = rawFrac.length >= 2 ? rawFrac.slice(0, 2) : rawFrac.padEnd(2, "0");
  return `${sign}₹${intPart}.${fracPart}`;
}

export function formatQty(value: string | null | undefined): string {
  if (value === null || value === undefined || value.trim() === "") {
    return "0";
  }
  const trimmed = value.trim();
  const match = /^(-)?(\d+)(?:\.(\d+))?$/.exec(trimmed);
  if (!match) {
    return trimmed;
  }
  const sign = match[1] ? "-" : "";
  const intPart = groupIndianDigits(match[2] ?? "0");
  const rawFrac = (match[3] ?? "").replace(/0+$/, "");
  return rawFrac ? `${sign}${intPart}.${rawFrac}` : `${sign}${intPart}`;
}
