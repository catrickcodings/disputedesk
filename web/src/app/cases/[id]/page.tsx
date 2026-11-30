import { ArrowLeft } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { CaseSkeleton, CaseView } from "@/components/case-view";
import { ApiError, api } from "@/lib/api";
import { currentReviewer } from "@/lib/auth";

export const metadata: Metadata = { title: "Case" };

export default function CasePage({ params }: PageProps<"/cases/[id]">) {
  return (
    <div className="pt-10">
      <Link
        href="/cases"
        className="mb-6 inline-flex items-center gap-1.5 rounded-full px-2 py-1 text-sm font-medium text-muted transition-colors hover:text-ink"
      >
        <ArrowLeft className="size-4" /> Review queue
      </Link>
      {/* params and the case are request-time data, so they stream inside Suspense. */}
      <Suspense fallback={<CaseSkeleton />}>
        <CaseLoader params={params} />
      </Suspense>
    </div>
  );
}

async function CaseLoader({ params }: { params: PageProps<"/cases/[id]">["params"] }) {
  const { id } = await params;
  const caseId = Number(id);
  if (!Number.isInteger(caseId) || caseId <= 0) notFound();

  const reviewer = await currentReviewer();
  let data;
  try {
    data = await api.getCase(caseId);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) notFound();
    throw err; // handled by error.tsx
  }
  return <CaseView data={data} reviewer={reviewer} />;
}
