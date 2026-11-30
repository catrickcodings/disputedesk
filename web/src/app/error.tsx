"use client";

import { RotateCw } from "lucide-react";
import { useEffect } from "react";

// Catches errors thrown while rendering a route (e.g. the API is down).
// Never shows stack traces or server messages to the user.
export default function RouteError({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <div className="mx-auto mt-[14vh] max-w-md text-center">
      <h1 className="text-2xl font-semibold tracking-tight text-ink">We couldn&rsquo;t load this page</h1>
      <p className="mt-2 text-[15px] leading-relaxed text-muted">
        The DisputeDesk API may be offline or slow to wake up. Please try again in a moment.
      </p>
      {error.digest && <p className="mt-2 font-mono text-xs text-faint">Reference: {error.digest}</p>}
      <button
        onClick={reset}
        className="mt-6 inline-flex items-center gap-2 rounded-full bg-accent px-5 py-2.5 text-[15px] font-semibold text-white transition-colors hover:bg-accent-deep"
      >
        <RotateCw className="size-4" /> Try again
      </button>
    </div>
  );
}
