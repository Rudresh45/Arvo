// env.ts - Reads and normalizes the public backend API base path configuration.
export const API_BASE_URL = (process.env.NEXT_PUBLIC_API_BASE_URL ?? "").replace(/\/+$/, "");

export const API_V1_PREFIX = "/api/v1";
