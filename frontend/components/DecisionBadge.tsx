import React from "react";
import type { CandidateStatus, Confidence, Decision } from "@/types";

export function DecisionBadge({ decision }: { decision: Decision }) {
  const styles: Record<Decision, string> = {
    Advance: "border-emerald-400/35 bg-emerald-400/12 text-emerald-300",
    Maybe: "border-amber-400/35 bg-amber-400/12 text-amber-200",
    Reject: "border-rose-400/35 bg-rose-400/12 text-rose-300",
  };
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-medium tracking-[-0.01em] ${styles[decision]}`}
    >
      {decision}
    </span>
  );
}

export function StatusBadge({ status }: { status: CandidateStatus }) {
  const styles: Record<CandidateStatus, string> = {
    pending: "border-white/20 bg-white/[0.06] text-white/75",
    parsing: "border-sky-400/30 bg-sky-400/10 text-sky-200",
    screening: "border-violet-400/30 bg-violet-400/10 text-violet-200",
    completed: "border-emerald-400/30 bg-emerald-400/10 text-emerald-200",
    error: "border-rose-400/40 bg-rose-400/15 text-rose-200",
  };
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-medium capitalize ${styles[status]}`}
    >
      {status}
    </span>
  );
}

export function ConfidenceBadge({ confidence }: { confidence: Confidence }) {
  return (
    <span className="inline-flex items-center rounded-full border border-white/15 bg-white/[0.05] px-2 py-0.5 text-[11px] text-white/80">
      {confidence}
    </span>
  );
}
