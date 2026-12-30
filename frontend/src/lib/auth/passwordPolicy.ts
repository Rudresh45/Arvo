// passwordPolicy.ts - Evaluates client-side password rules matching Django validators and canonical org slugs.
const COMMON_PASSWORDS = new Set([
  "password",
  "password123",
  "password1234",
  "1234567890",
  "12345678901",
  "qwerty12345",
  "welcome123",
  "admin12345",
  "letmein123",
  "changeme123",
  "arvoerp123",
  "iloveyou123",
]);

export interface PasswordRuleResult {
  id: "length" | "numeric" | "common" | "similarity";
  label: string;
  passed: boolean;
}

export interface PasswordEvaluation {
  rules: PasswordRuleResult[];
  score: 0 | 1 | 2 | 3 | 4;
  label: "Too weak" | "Weak" | "Fair" | "Good" | "Strong";
  valid: boolean;
}

function similarityTokens(email: string, fullName: string): string[] {
  const [local = "", domain = ""] = email.trim().toLowerCase().split("@");
  const domainParts = domain.split(".").slice(0, -1);
  const parts = [...local.split(/[._\-+]/), ...domainParts, ...fullName.trim().toLowerCase().split(/\s+/)];
  return parts.filter((token) => token.length >= 3);
}

export function evaluatePassword(password: string, email: string, fullName: string): PasswordEvaluation {
  const lower = password.toLowerCase();
  const minLength = password.length >= 10;
  const notAllNumeric = password.length > 0 && !/^\d+$/.test(password);
  const notCommon = password.length > 0 && !COMMON_PASSWORDS.has(lower);
  const tokens = similarityTokens(email, fullName);
  const notSimilar = password.length > 0 && !tokens.some((token) => lower.includes(token));

  const rules: PasswordRuleResult[] = [
    { id: "length", label: "At least 10 characters", passed: minLength },
    { id: "numeric", label: "Not entirely numeric", passed: notAllNumeric },
    { id: "common", label: "Not a common password", passed: notCommon },
    { id: "similarity", label: "Distinct from your name and email", passed: notSimilar },
  ];

  const valid = rules.every((rule) => rule.passed);
  const bonus = [/[a-z]/.test(password) && /[A-Z]/.test(password), /\d/.test(password), /[^A-Za-z0-9]/.test(password), password.length >= 14].filter(Boolean).length;
  let score: 0 | 1 | 2 | 3 | 4 = 0;
  if (password.length > 0) {
    if (!minLength) {
      score = 1;
    } else if (!valid) {
      score = rules.filter((r) => r.passed).length >= 3 ? 2 : 1;
    } else {
      score = bonus >= 3 ? 4 : bonus >= 1 ? 3 : 2;
    }
  }

  const labelMap: Record<0 | 1 | 2 | 3 | 4, PasswordEvaluation["label"]> = {
    0: "Too weak",
    1: "Weak",
    2: "Fair",
    3: "Good",
    4: "Strong",
  };

  return { rules, score, label: labelMap[score], valid };
}

export function slugifyOrganization(name: string): string {
  return name
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 100);
}
