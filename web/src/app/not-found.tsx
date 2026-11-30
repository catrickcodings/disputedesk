import Link from "next/link";

export default function NotFound() {
  return (
    <div className="mx-auto mt-[16vh] max-w-md text-center">
      <p className="font-serif text-6xl italic text-accent">404</p>
      <h1 className="mt-3 text-2xl font-semibold tracking-tight text-ink">Nothing here</h1>
      <p className="mt-2 text-[15px] text-muted">That case or page doesn&rsquo;t exist.</p>
      <div className="mt-6 flex justify-center gap-3">
        <Link href="/cases" className="rounded-full bg-white px-5 py-2.5 text-[15px] font-semibold text-ink ring-1 ring-line-strong hover:ring-accent/40">
          Review queue
        </Link>
        <Link href="/" className="rounded-full bg-accent px-5 py-2.5 text-[15px] font-semibold text-white hover:bg-accent-deep">
          New complaint
        </Link>
      </div>
    </div>
  );
}
