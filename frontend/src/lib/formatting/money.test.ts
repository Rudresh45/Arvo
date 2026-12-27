// money.test.ts - Verifies Indian INR decimal formatting and quantity trimming without float math.
import { describe, expect, it } from "vitest";
import { formatInr, formatQty } from "@/lib/formatting/money";

describe("formatInr", () => {
  it("formats Indian digit grouping exactly from decimal strings", () => {
    expect(formatInr("0")).toBe("₹0.00");
    expect(formatInr("18400.00")).toBe("₹18,400.00");
    expect(formatInr("12345678.9")).toBe("₹1,23,45,678.90");
    expect(formatInr("-99999.50")).toBe("-₹99,999.50");
  });
});

describe("formatQty", () => {
  it("trims trailing fractional zeros safely", () => {
    expect(formatQty("10.000000")).toBe("10");
    expect(formatQty("1250.250000")).toBe("1,250.25");
    expect(formatQty(null)).toBe("0");
  });
});
