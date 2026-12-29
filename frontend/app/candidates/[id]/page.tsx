"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Download,
  Sparkles,
  XCircle,
} from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { OrbitBackdrop } from "@/components/OrbitBackdrop";
import {
  ConfidenceBadge,
  DecisionBadge,
  StatusBadge,
} from "@/components/DecisionBadge";
import { apiFetch, getResumeDownloadUrl } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { CandidateDetail, Decision, SimilarCandidate } from "@/types";

export default function CandidateDetailPage() {
  const params = useParams<{ id: string }>();
  const candidateId = params.id;
  const router = useRouter();
  const { user, loading: authLoading } = useAuth();

  const [candidate, setCandidate] = useState<CandidateDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Override state
  const [overrideDecision, setOverrideDecision] = useState<Decision>("Advance");
  const [overrideReason, setOverrideReason] = useState("");
  const [overriding, setOverriding] = useState(false);

  // Semantic matching state
  const [similar, setSimilar] = useState<SimilarCandidate[] | null>(null);
  const [loadingSimilar, setLoadingSimilar] = useState(false);

  const loadCandidate = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<CandidateDetail>(`/candidates/${candidateId}`);
      setCandidate(data);
      if (data.screening_result) {
        setOverrideDecision(data.screening_result.effective_decision);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load candidate.");
    } finally {
      setLoading(false);
    }
  }, [candidateId]);

  useEffect(() => {
    if (!authLoading && !user) {
      router.replace("/login");
      return;
    }
    if (user && candidateId) loadCandidate();
  }, [authLoading, user, candidateId, router, loadCandidate]);

  const handleOverride = async (e: React.FormEvent) => {
    e.preventDefault();
    setOverriding(true);
    setError(null);
    try {
      await apiFetch(`/candidates/${candidateId}/override`, {
        method: "POST",
        body: JSON.stringify({
          decision: overrideDecision,
          reason: overrideReason,
        }),
      });
      setOverrideReason("");
      await loadCandidate();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Override failed.");
    } finally {
      setOverriding(false);
    }
  };

  const handleShowSimilar = async () => {
    setLoadingSimilar(true);
    try {
      const items = await apiFetch<SimilarCandidate[]>(
        `/candidates/${candidateId}/similar?limit=5`
      );
      setSimilar(items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load similar candidates.");
    } finally {
      setLoadingSimilar(false);
    }
  };

  const canOverride = user?.role === "recruiter" || user?.role === "admin";
  const sr = candidate?.screening_result;

  return (
    <div className="relative min-h-screen bg-black text-white">
      <OrbitBackdrop subtle />
      <Navbar />

      <main className="relative z-10 mx-auto max-w-[1120px] px-5 py-10">
        {candidate && (
          <Link
            href={`/jobs/${candidate.job_id}`}
            className="inline-flex items-center gap-1.5 text-[12.5px] text-white/55 hover:text-white"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to job candidates
          </Link>
        )}

        {loading ? (
          <div className="mt-10 text-sm text-white/50">Loading screening result...</div>
        ) : !candidate ? (
          <div className="mt-10 text-sm text-rose-300">{error || "Candidate not found."}</div>
        ) : (
          <div className="mt-5 grid gap-6 lg:grid-cols-3">
            {/* Main Column */}
            <div className="space-y-5 lg:col-span-2">
              <div className="orbit-glass rounded-2xl p-6">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <h1 className="text-[26px] font-medium tracking-[-0.03em]">
                      {candidate.candidate_name || candidate.original_filename}
                    </h1>
                    <p className="mt-1 text-[12.5px] text-white/50">
                      {candidate.original_filename} ·{" "}
                      {candidate.parser_used || "pending parser"}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge status={candidate.status} />
                    {sr && <DecisionBadge decision={sr.effective_decision} />}
                    {sr && <ConfidenceBadge confidence={sr.confidence} />}
                  </div>
                </div>

                {error && (
                  <div className="mt-4 rounded-[10px] border border-rose-400/35 bg-rose-400/10 px-3 py-2 text-[12.5px] text-rose-200">
                    {error}
                  </div>
                )}

                {candidate.error_message && (
                  <div className="mt-5 rounded-[12px] border border-rose-400/35 bg-rose-400/10 p-4 text-[12.5px] text-rose-200 whitespace-pre-wrap">
                    {candidate.error_message}
                  </div>
                )}

                {sr && (
                  <>
                    <div className="mt-6 flex flex-wrap items-center gap-6 border-t border-white/[0.08] pt-5">
                      <div>
                        <span className="text-[11px] uppercase tracking-[0.06em] text-white/45">
                          Score
                        </span>
                        <div className="mt-0.5 text-[32px] font-medium tracking-[-0.03em]">
                          {sr.score}
                          <span className="text-[15px] text-white/40">/100</span>
                        </div>
                      </div>
                      <div className="flex-1 min-w-[200px]">
                        <span className="text-[11px] uppercase tracking-[0.06em] text-white/45">
                          Recommended Next Step
                        </span>
                        <p className="mt-1 text-[13.5px] text-white/90">
                          {sr.recommended_next_step}
                        </p>
                      </div>
                    </div>

                    <div className="mt-6">
                      <h2 className="text-[12px] font-medium uppercase tracking-[0.06em] text-white/45">
                        Rationale
                      </h2>
                      <p className="mt-2 text-[13.5px] leading-relaxed text-white/80">
                        {sr.rationale}
                      </p>
                    </div>

                    <div className="mt-6 grid gap-4 sm:grid-cols-2">
                      <div className="rounded-xl border border-emerald-400/20 bg-emerald-400/[0.04] p-4">
                        <h3 className="flex items-center gap-1.5 text-[12px] font-medium text-emerald-300">
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          Mandatory Requirements Met
                        </h3>
                        <ul className="mt-2.5 space-y-1.5 text-[12.5px] text-white/75">
                          {sr.mandatory_requirements_met.length ? (
                            sr.mandatory_requirements_met.map((item, i) => (
                              <li key={i}>• {item}</li>
                            ))
                          ) : (
                            <li className="text-white/40">None listed</li>
                          )}
                        </ul>
                      </div>

                      <div className="rounded-xl border border-rose-400/20 bg-rose-400/[0.04] p-4">
                        <h3 className="flex items-center gap-1.5 text-[12px] font-medium text-rose-300">
                          <XCircle className="h-3.5 w-3.5" />
                          Mandatory Requirements Unmet
                        </h3>
                        <ul className="mt-2.5 space-y-1.5 text-[12.5px] text-white/75">
                          {sr.mandatory_requirements_unmet.length ? (
                            sr.mandatory_requirements_unmet.map((item, i) => (
                              <li key={i}>• {item}</li>
                            ))
                          ) : (
                            <li className="text-white/40">None unmet</li>
                          )}
                        </ul>
                      </div>
                    </div>

                    {sr.concerns_or_flags.length > 0 && (
                      <div className="mt-4 rounded-xl border border-amber-400/20 bg-amber-400/[0.04] p-4">
                        <h3 className="flex items-center gap-1.5 text-[12px] font-medium text-amber-200">
                          <AlertTriangle className="h-3.5 w-3.5" />
                          Concerns &amp; Flags
                        </h3>
                        <ul className="mt-2 space-y-1 text-[12.5px] text-white/75">
                          {sr.concerns_or_flags.map((c, i) => (
                            <li key={i}>• {c}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </>
                )}
              </div>

              {/* Extracted Resume Text */}
              <div className="orbit-glass rounded-2xl p-6">
                <div className="flex items-center justify-between">
                  <h2 className="text-[14px] font-medium tracking-[-0.01em]">
                    Extracted Resume Text
                  </h2>
                  <a
                    href={getResumeDownloadUrl(candidate.id)}
                    target="_blank"
                    rel="noreferrer"
                    className="orbit-btn-ghost h-8 px-3 text-[12px] gap-1.5"
                  >
                    <Download className="h-3.5 w-3.5" />
                    Download original
                  </a>
                </div>
                <pre className="mt-4 max-h-[380px] overflow-auto rounded-xl border border-white/[0.08] bg-black/60 p-4 font-mono text-[12px] leading-relaxed text-white/70 whitespace-pre-wrap">
                  {candidate.raw_extracted_text || "No extracted text available yet."}
                </pre>
              </div>
            </div>

            {/* Sidebar */}
            <div className="space-y-5">
              {/* Override Decision */}
              {sr && canOverride && (
                <div className="orbit-glass rounded-2xl p-5">
                  <h2 className="text-[14px] font-medium">Override Decision</h2>
                  <p className="mt-1 text-[12px] text-white/50">
                    Recorded permanently in the audit trail.
                  </p>
                  <form onSubmit={handleOverride} className="mt-4 space-y-3">
                    <select
                      value={overrideDecision}
                      onChange={(e) => setOverrideDecision(e.target.value as Decision)}
                      className="orbit-select w-full"
                    >
                      <option value="Advance">Advance</option>
                      <option value="Maybe">Maybe</option>
                      <option value="Reject">Reject</option>
                    </select>
                    <textarea
                      required
                      minLength={3}
                      rows={3}
                      value={overrideReason}
                      onChange={(e) => setOverrideReason(e.target.value)}
                      className="orbit-input text-[12.5px]"
                      placeholder="Reason for overriding the AI decision..."
                    />
                    <button
                      type="submit"
                      disabled={overriding}
                      className="orbit-btn-solid h-9 w-full text-[12.5px]"
                    >
                      {overriding ? "Saving..." : "Save override"}
                    </button>
                  </form>
                </div>
              )}

              {/* Semantic Candidate Matching */}
              <div className="orbit-glass rounded-2xl p-5">
                <h2 className="flex items-center gap-2 text-[14px] font-medium">
                  <Sparkles className="h-4 w-4 text-white/80" />
                  Semantic Matching
                </h2>
                <p className="mt-1 text-[12px] text-white/50">
                  Find similar candidates across all jobs using pgvector cosine similarity.
                </p>
                <button
                  onClick={handleShowSimilar}
                  disabled={loadingSimilar}
                  className="orbit-btn-ghost mt-4 h-9 w-full text-[12.5px]"
                >
                  {loadingSimilar ? "Searching..." : "Show similar candidates"}
                </button>

                {similar !== null && (
                  <div className="mt-4 space-y-2.5">
                    {similar.length === 0 ? (
                      <p className="text-[12px] text-white/45">
                        No similar candidates with embeddings found.
                      </p>
                    ) : (
                      similar.map((s) => (
                        <Link
                          key={s.candidate_id}
                          href={`/candidates/${s.candidate_id}`}
                          className="block rounded-xl border border-white/10 bg-white/[0.03] p-3 transition hover:border-white/25"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="truncate text-[13px] font-medium">
                              {s.candidate_name || s.original_filename}
                            </span>
                            <span className="font-mono text-[11px] text-white/70">
                              {Math.round(s.similarity * 100)}%
                            </span>
                          </div>
                          <div className="mt-1 text-[11.5px] text-white/45">
                            {s.job_title || "Unknown job"}
                            {s.score !== null ? ` · Score ${s.score}` : ""}
                          </div>
                        </Link>
                      ))
                    )}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
