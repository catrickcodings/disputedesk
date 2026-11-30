import Link from "next/link";

/** Text-only logo: a clean sans "dispute" meets an italic serif "desk". */
export function Wordmark() {
  return (
    <Link
      href="/"
      aria-label="DisputeDesk home"
      className="group inline-flex items-baseline text-[1.45rem] leading-none tracking-tight"
    >
      <span className="font-sans font-semibold text-ink">dispute</span>
      <span className="bg-gradient-to-r from-accent via-[#4f7cf7] to-teal bg-clip-text pr-0.5 font-serif text-[1.7rem] italic text-transparent">
        desk
      </span>
      <span
        aria-hidden
        className="ml-0.5 size-1.5 translate-y-[-0.1rem] rounded-full bg-teal transition-transform duration-300 group-hover:scale-125"
      />
    </Link>
  );
}
