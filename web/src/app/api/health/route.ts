// Liveness check for the hosting platform (not behind the auth gate in proxy.ts).
export function GET() {
  return Response.json({ status: "ok" });
}
