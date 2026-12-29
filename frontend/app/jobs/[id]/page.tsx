"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  ArrowLeft,
  ChevronLeft,
  ChevronRight,
  RefreshCw,
  UploadCloud,
} from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { OrbitBackdrop } from "@/components/OrbitBackdrop";
import {
  ConfidenceBadge,
  DecisionBadge,
  StatusBadge,
} from "@/components/DecisionBadge";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Candidate, Job, PaginatedResponse } from "@/types";

export default function JobDetailPage() {
  const params = useParams<{ id: string }>();
  const jobId = params.id;
  const router = useRouter();
  const { user, loading: authLoading } = useAuth();

  const [job, setJob] = useState<Job | null>(null);
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);

  const [decision, setDecision] = useState("");
  const [confidence, setConfidence] = useState("");
  const [minScore, setMinScore] = useState("");
  const [sortBy, setSortBy] = useState<"created_at" | "score">("score");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("desc");

  const [uploading, setUploading] = useState(false);
  const [uploadMsg, setUploadMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const qs = new URLSearchParams({
        page: String(page),
        page_size: "20",
        sort_by: sortBy,
        sort_dir: sortDir,
      });
      if (decision) qs.set("decision", decision);
      if (confidence) qs.set("confidence", confidence);
      if (minScore) qs.set("min_score", minScore);

      const [jobData, candData] = await Promise.all([
        apiFetch<Job>(`/jobs/${jobId}`),
        apiFetch<PaginatedResponse<Candidate>>(
          `/jobs/${jobId}/candidates?${qs.toString()}`
        ),
      ]);
      setJob(jobData);
      setCandidates(candData.items);
      setTotal(candData.total);
      setPages(Math.max(1, candData.pages));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load job.");
    } finally {
      setLoading(false);
    }
  }, [jobId, page, decision, confidence, minScore, sortBy, sortDir]);

  useEffect(() => {
    if (!authLoading && !user) {
      router.replace("/login");
      return;
    }
    if (user && jobId) fetchData();
  }, [authLoading, user, jobId, router, fetchData]);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;
    setUploading(true);
    setUploadMsg(null);
    setError(null);
    try {
      const formData = new FormData();
      Array.from(files).forEach((f) => formData.append("files", f));
      const res = await apiFetch<{
        accepted: Candidate[];
        rejected: { filename: string; reason: string }[];
      }>(`/jobs/${jobId}/candidates/upload`, {
        method: "POST",
        body: formData,
      });
      const msg = `Uploaded ${res.accepted.length} resume(s) for background screening.${
        res.rejected.length
          ? ` Rejected ${res.rejected.length}: ${res.rejected
              .map((r) => `${r.filename} (${r.reason})`)
              .join(", ")}`
          : ""
      }`;
      setUploadMsg(msg);
      await fetchData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const canUpload = user?.role === "recruiter" || user?.role === "admin";

  return (
    <div className="relative min-h-screen bg-black text-white">
      <OrbitBackdrop subtle />
      <Navbar />

      <main className="relative z-10 mx-auto max-w-[1120px] px-5 py-10">
        <Link
          href="/dashboard"
          className="inline-flex items-center gap-1.5 text-[12.5px] text-white/55 hover:text-white"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to jobs
        </Link>

        {job && (
          <div className="mt-4 flex flex-wrap items-start justify-between gap-4">
            <div className="max-w-[700px]">
              <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-white/45">
                {job.department} · {job.status}
              </p>
              <h1 className="mt-1 text-[28px] font-medium tracking-[-0.03em]">
                {job.title}
              </h1>
              <p className="mt-2 text-[13.5px] leading-relaxed text-white/55">
                {job.description}
              </p>
            </div>

            {canUpload && (
              <label className="orbit-btn-solid h-10 cursor-pointer gap-2">
                <UploadCloud className="h-4 w-4" />
                {uploading ? "Uploading..." : "Upload Resumes"}
                <input
                  type="file"
                  multiple
                  accept=".pdf,.docx"
                  onChange={handleUpload}
                  className="hidden"
                  disabled={uploading}
                />
              </label>
            )}
          </div>
        )}

        {uploadMsg && (
          <div className="mt-5 rounded-[12px] border border-emerald-400/30 bg-emerald-400/10 px-4 py-3 text-[13px] text-emerald-200">
            {uploadMsg}
          </div>
        )}
        {error && (
          <div className="mt-5 rounded-[12px] border border-rose-400/35 bg-rose-400/10 px-4 py-3 text-[13px] text-rose-200">
            {error}
          </div>
        )}

        {/* Filter Bar */}
        <div className="orbit-glass mt-8 flex flex-wrap items-center justify-between gap-3 rounded-2xl p-3.5">
          <div className="flex flex-wrap items-center gap-2.5">
            <select
              value={decision}
              onChange={(e) => {
                setDecision(e.target.value);
                setPage(1);
              }}
              className="orbit-select"
            >
              <option value="">All decisions</option>
              <option value="Advance">Advance</option>
              <option value="Maybe">Maybe</option>
              <option value="Reject">Reject</option>
            </select>

            <select
              value={confidence}
              onChange={(e) => {
                setConfidence(e.target.value);
                setPage(1);
              }}
              className="orbit-select"
            >
              <option value="">All confidence</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>

            <input
              type="number"
              min={0}
              max={100}
              value={minScore}
              onChange={(e) => {
                setMinScore(e.target.value);
                setPage(1);
              }}
              placeholder="Min score"
              className="orbit-select w-24"
            />

            <select
              value={`${sortBy}:${sortDir}`}
              onChange={(e) => {
                const [by, dir] = e.target.value.split(":") as [
                  "created_at" | "score",
                  "asc" | "desc"
                ];
                setSortBy(by);
                setSortDir(dir);
                setPage(1);
              }}
              className="orbit-select"
            >
              <option value="score:desc">Score: High to Low</option>
              <option value="score:asc">Score: Low to High</option>
              <option value="created_at:desc">Uploaded: Newest</option>
              <option value="created_at:asc">Uploaded: Oldest</option>
            </select>
          </div>

          <button
            onClick={fetchData}
            className="orbit-btn-ghost h-8 px-3 text-[12px] gap-1.5"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        </div>

        {/* Candidates Table */}
        <div className="orbit-glass mt-4 overflow-x-auto rounded-2xl">
          <table className="w-full min-w-[720px] text-left text-[13px]">
            <thead className="border-b border-white/[0.08] text-[11px] uppercase tracking-[0.06em] text-white/45">
              <tr>
                <th className="px-5 py-3.5 font-medium">Candidate</th>
                <th className="px-4 py-3.5 font-medium">Status</th>
                <th className="px-4 py-3.5 font-medium">Decision</th>
                <th className="px-4 py-3.5 font-medium">Score</th>
                <th className="px-4 py-3.5 font-medium">Confidence</th>
                <th className="px-4 py-3.5 font-medium">Uploaded</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.06]">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-5 py-10 text-center text-white/45">
                    Loading candidates...
                  </td>
                </tr>
              ) : candidates.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-12 text-center text-white/45">
                    No candidates match the current filters.
                  </td>
                </tr>
              ) : (
                candidates.map((c) => (
                  <tr
                    key={c.id}
                    className="transition hover:bg-white/[0.03]"
                  >
                    <td className="px-5 py-3.5">
                      <Link
                        href={`/candidates/${c.id}`}
                        className="font-medium text-white hover:underline"
                      >
                        {c.candidate_name || c.original_filename}
                      </Link>
                      <div className="text-[11.5px] text-white/45">
                        {c.original_filename}
                      </div>
                    </td>
                    <td className="px-4 py-3.5">
                      <StatusBadge status={c.status} />
                    </td>
                    <td className="px-4 py-3.5">
                      {c.screening_result ? (
                        <DecisionBadge
                          decision={c.screening_result.effective_decision}
                        />
                      ) : (
                        <span className="text-white/35">—</span>
                      )}
                    </td>
                    <td className="px-4 py-3.5 font-mono text-[13px]">
                      {c.screening_result ? (
                        <span>{c.screening_result.score}/100</span>
                      ) : (
                        <span className="text-white/35">—</span>
                      )}
                    </td>
                    <td className="px-4 py-3.5">
                      {c.screening_result ? (
                        <ConfidenceBadge confidence={c.screening_result.confidence} />
                      ) : (
                        <span className="text-white/35">—</span>
                      )}
                    </td>
                    <td className="px-4 py-3.5 text-[12px] text-white/50">
                      {new Date(c.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="mt-4 flex items-center justify-between text-[12px] text-white/50">
          <span>
            {total} total candidate{total === 1 ? "" : "s"}
          </span>
          <div className="flex items-center gap-2">
            <button
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
              className="orbit-btn-ghost h-8 px-2.5"
            >
              <ChevronLeft className="h-3.5 w-3.5" />
            </button>
            <span>
              Page {page} of {pages}
            </span>
            <button
              disabled={page >= pages}
              onClick={() => setPage((p) => p + 1)}
              className="orbit-btn-ghost h-8 px-2.5"
            >
              <ChevronRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </main>
    </div>
  );
}
