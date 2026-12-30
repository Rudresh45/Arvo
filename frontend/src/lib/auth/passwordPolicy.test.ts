// passwordPolicy.test.ts - Verifies password rule evaluation and canonical organization slug normalization.
import { describe, expect, it } from "vitest";
import { evaluatePassword, slugifyOrganization } from "@/lib/auth/passwordPolicy";

describe("evaluatePassword", () => {
  it("rejects short, all-numeric, common, and similar passwords", () => {
    const short = evaluatePassword("short1!", "ravi@acme.in", "Ravi Kumar");
    expect(short.valid).toBe(false);
    expect(short.score).toBe(1);
    expect(short.label).toBe("Weak");
    expect(evaluatePassword("123456789012", "ravi@acme.in", "Ravi Kumar").valid).toBe(false);
    expect(evaluatePassword("password123", "ravi@acme.in", "Ravi Kumar").valid).toBe(false);
    expect(evaluatePassword("MyRaviStrong!9", "ravi@acme.in", "Ravi Kumar").valid).toBe(false);
    expect(evaluatePassword("AcmeOffice!2026", "ravi@acme.in", "Ravi Kumar").valid).toBe(false);
  });

  it("accepts strong distinct passwords meeting backend rules", () => {
    const res = evaluatePassword("Cedar-Harbor#84", "ravi@acme.in", "Ravi Kumar");
    expect(res.valid).toBe(true);
    expect(res.score).toBe(4);
    expect(res.label).toBe("Strong");
  });
});

describe("slugifyOrganization", () => {
  it("normalizes names to canonical lowercase slugs", () => {
    expect(slugifyOrganization("  Kaveri Traders Pvt. Ltd.  ")).toBe("kaveri-traders-pvt-ltd");
    expect(slugifyOrganization("---")).toBe("");
  });
});
