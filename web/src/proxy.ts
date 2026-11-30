// Access gate for the whole reviewer console (pages AND Server Actions, which are
// public POST endpoints). Set WEB_BASIC_AUTH="user:password" in production.
// In a real bank this would be SSO (e.g. OIDC with the corporate identity provider).
import { NextResponse, type NextRequest } from "next/server";

function safeEqual(a: string, b: string): boolean {
  // Constant-time comparison: timing doesn't reveal how many characters matched.
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

export function proxy(request: NextRequest) {
  const expected = process.env.WEB_BASIC_AUTH;
  if (!expected) return NextResponse.next(); // local dev: gate disabled

  const header = request.headers.get("authorization") ?? "";
  if (header.startsWith("Basic ")) {
    try {
      if (safeEqual(atob(header.slice(6)), expected)) return NextResponse.next();
    } catch {
      /* malformed base64 -> fall through to 401 */
    }
  }
  return new NextResponse("Authentication required", {
    status: 401,
    headers: { "WWW-Authenticate": 'Basic realm="DisputeDesk", charset="UTF-8"' },
  });
}

export const config = {
  // Everything except Next's static assets and the health check.
  matcher: ["/((?!_next/static|_next/image|favicon.ico|api/health).*)"],
};
