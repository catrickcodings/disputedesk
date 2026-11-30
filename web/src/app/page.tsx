import { Composer } from "@/components/composer";
import { ModeToggle } from "@/components/mode-toggle";

export default function HomePage() {
  return (
    <section className="flex flex-col items-center pt-[11vh]">
      <h1 className="text-center text-[2.6rem] font-normal tracking-[-0.025em] text-ink sm:text-[2.9rem]">
        What&rsquo;s the customer saying?
      </h1>
      <p className="mt-3 max-w-xl text-center text-[15px] leading-relaxed text-muted">
        Paste a complaint. DisputeDesk checks the account and the policy, drafts a reply with
        sources, and a person approves it.
      </p>
      <div className="mt-9 w-full">
        <Composer toggle={<ModeToggle />} />
      </div>
    </section>
  );
}
