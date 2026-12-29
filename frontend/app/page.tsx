import Link from "next/link";
import { ArrowRight, ShieldCheck, Sparkles, Workflow } from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { OrbitBackdrop } from "@/components/OrbitBackdrop";

export default function LandingPage() {
  return (
    <div className="relative min-h-screen overflow-x-clip bg-black text-white">
      <OrbitBackdrop />
      <Navbar />

      <main className="relative z-10 mx-auto max-w-[1040px] px-5 pt-20 pb-28 text-center md:pt-28">
        {/* Eyebrow Pill (Orbit reference style) */}
        <div className="animate-orbit-rise flex justify-center">
          <Link
            href="/dashboard"
            className="inline-flex h-6 items-center gap-2 rounded-full border border-white/15 bg-white/[0.10] pl-1 pr-2.5 text-[12px] text-white/90 backdrop-blur-md transition hover:bg-white/[0.16]"
          >
            <span className="inline-flex h-4 items-center rounded-full bg-white px-2 text-[10px] font-semibold tracking-[-0.01em] text-black">
              New
            </span>
            <span className="tracking-[-0.02em]">
              pgvector semantic matching is live
            </span>
            <ArrowRight className="h-3 w-3 text-white/80" />
          </Link>
        </div>

        {/* Hero Headline */}
        <h1
          className="animate-orbit-rise mx-auto mt-6 max-w-[780px] text-[42px] font-medium leading-[1.03] tracking-[-0.03em] text-white sm:text-[56px]"
          style={{ animationDelay: "0.08s" }}
        >
          See beyond resumes.
          <br />
          Hire with clarity.
        </h1>

        {/* Subheadline */}
        <p
          className="animate-orbit-rise mx-auto mt-6 max-w-[600px] text-[15.5px] leading-[1.6] tracking-[-0.01em] text-white/55"
          style={{ animationDelay: "0.16s" }}
        >
          Async PDF &amp; DOCX parsing, strict JSON LLM screening, human-in-the-loop
          overrides, and immutable audit trails built for internal hiring teams.
        </p>

        {/* CTA Pair */}
        <div
          className="animate-orbit-rise mt-8 flex items-center justify-center gap-2.5"
          style={{ animationDelay: "0.24s" }}
        >
          <Link href="/login" className="orbit-btn-ghost h-10 px-5 text-[13px]">
            Sign in
          </Link>
          <Link href="/dashboard" className="orbit-btn-solid h-10 px-5 text-[13px]">
            Open workspace
          </Link>
        </div>

        {/* Feature Cards */}
        <section
          id="features"
          className="mt-28 grid gap-4 text-left md:grid-cols-3"
        >
          <div id="architecture" className="orbit-glass rounded-2xl p-6">
            <Workflow className="h-5 w-5 text-white/85" />
            <h2 className="mt-4 text-[15px] font-medium tracking-[-0.02em]">
              Async Screening Pipeline
            </h2>
            <p className="mt-2 text-[13px] leading-relaxed text-white/55">
              Upload multiple PDF/DOCX resumes at once. Celery workers extract text via
              AWS Textract with automatic pdfplumber fallback and run strict-schema LLM
              evaluation with repair retry.
            </p>
          </div>

          <div className="orbit-glass rounded-2xl p-6">
            <Sparkles className="h-5 w-5 text-white/85" />
            <h2 className="mt-4 text-[15px] font-medium tracking-[-0.02em]">
              Semantic Candidate Matching
            </h2>
            <p className="mt-2 text-[13px] leading-relaxed text-white/55">
              Embeddings stored in PostgreSQL with pgvector let recruiters surface
              similar candidates across all open and historical requisitions in one
              click.
            </p>
          </div>

          <div id="security" className="orbit-glass rounded-2xl p-6">
            <ShieldCheck className="h-5 w-5 text-white/85" />
            <h2 className="mt-4 text-[15px] font-medium tracking-[-0.02em]">
              Immutable Audit Trail
            </h2>
            <p className="mt-2 text-[13px] leading-relaxed text-white/55">
              Every job edit, resume upload, AI decision, human override with reason,
              and candidate deletion is logged with actor, IP, and before/after diffs.
            </p>
          </div>
        </section>
      </main>
    </div>
  );
}
