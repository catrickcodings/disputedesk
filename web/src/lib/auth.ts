// Who is signed in, from the Basic-auth header that src/proxy.ts already verified.
// Server-only: identity must never be taken from anything the browser can edit.
import "server-only";

import { headers } from "next/headers";

/** True when the access gate (WEB_BASIC_AUTH) is switched on. */
export function authEnabled(): boolean {
  return Boolean(process.env.WEB_BASIC_AUTH);
}

/**
 * The signed-in username, or null when the gate is off (local dev).
 * Re-checks the credentials instead of trusting that proxy.ts ran.
 */
export async function currentReviewer(): Promise<string | null> {
  const expected = process.env.WEB_BASIC_AUTH;
  if (!expected) return null;
  const header = (await headers()).get("authorization") ?? "";
  if (!header.startsWith("Basic ")) return null;
  let decoded: string;
  try {
    decoded = atob(header.slice(6));
  } catch {
    return null;
  }
  if (decoded !== expected) return null;
  return decoded.slice(0, decoded.indexOf(":")) || null;
}
