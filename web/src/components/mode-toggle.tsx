"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const MODES = [
  { href: "/", label: "New complaint", match: (p: string) => p === "/" },
  { href: "/cases", label: "Review queue", match: (p: string) => p.startsWith("/cases") },
] as const;

/** The "Chat / Task" style switch under the composer, backed by real routes. */
export function ModeToggle() {
  const pathname = usePathname();
  return (
    <nav aria-label="Views" className="flex justify-center">
      <ul className="inline-flex items-center gap-1 rounded-full p-1">
        {MODES.map((m) => {
          const active = m.match(pathname);
          return (
            <li key={m.href}>
              <Link
                href={m.href}
                aria-current={active ? "page" : undefined}
                className={`block rounded-full px-4 py-1.5 text-[15px] font-medium transition-all ${
                  active
                    ? "bg-white text-ink shadow-[0_1px_2px_rgb(27_31_39/0.08),0_4px_14px_rgb(27_31_39/0.06)]"
                    : "text-muted hover:text-ink"
                }`}
              >
                {m.label}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
