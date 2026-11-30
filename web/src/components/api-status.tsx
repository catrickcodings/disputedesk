import { api } from "@/lib/api";

/** Server Component: pings the API's /health on each request. Wrapped in <Suspense> by the header. */
export async function ApiStatus() {
  let online = false;
  try {
    online = (await api.health()).status === "ok";
  } catch {
    online = false;
  }
  return (
    <span
      className="inline-flex items-center gap-2 rounded-full bg-white/70 px-3.5 py-2 text-[13px] font-medium text-ink shadow-[0_1px_2px_rgb(27_31_39/0.06)] ring-1 ring-line backdrop-blur"
      role="status"
    >
      <span className={`relative flex size-2`}>
        {online && <span className="absolute inline-flex size-full animate-ping rounded-full bg-ok/50" />}
        <span className={`relative inline-flex size-2 rounded-full ${online ? "bg-ok" : "bg-danger"}`} />
      </span>
      {online ? "API connected" : "API offline"}
    </span>
  );
}

export function ApiStatusFallback() {
  return <span className="skeleton inline-block h-9 w-36 rounded-full" aria-hidden />;
}
