"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Briefcase, Plus, Users, X } from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { OrbitBackdrop } from "@/components/OrbitBackdrop";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Job, JobStatus, PaginatedResponse } from "@/types";

export default function DashboardPage() {
  const { user, loading: authLoading } = useAuth();
  const router = useRouter();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);

  // Create job form state
  const [title, setTitle] = useState("");
  const [department, setDepartment] = useState("Engineering");
  const [description, setDescription] = useState("");
  const [mandatory, setMandatory] = useState("");
  const [preferred, setPreferred] = useState("");
  const [disqualifiers, setDisqualifiers] = useState("");
  const [creating, setCreating] = useState(false);

  const loadJobs = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const qs = statusFilter ? `?status=${statusFilter}` : "";
      const data = await apiFetch<PaginatedResponse<Job>>(`/jobs${qs}`);
      setJobs(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load jobs.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    if (!authLoading && !user) {
      router.replace("/login");
      return;
    }
    if (user) loadJobs();
  }, [authLoading, user, router, loadJobs]);

  const splitLines = (raw: string) =>
    raw
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean);

  const handleCreateJob = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    setError(null);
    try {
      await apiFetch<Job>("/jobs", {
        method: "POST",
        body: JSON.stringify({
          title,
          department,
          description,
          mandatory_requirements: splitLines(mandatory),
          preferred_qualifications: splitLines(preferred),
          automatic_disqualifiers: splitLines(disqualifiers),
          status: "open" as JobStatus,
        }),
      });
      setTitle("");
      setDescription("");
      setMandatory("");
      setPreferred("");
      setDisqualifiers("");
      setShowCreate(false);
      await loadJobs();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create job.");
    } finally {
      setCreating(false);
    }
  };

  const canManageJobs = user?.role === "recruiter" || user?.role === "admin";

  return (
    <div className="relative min-h-screen bg-black text-white">
      <OrbitBackdrop subtle />
      <Navbar />

      <main className="relative z-10 mx-auto max-w-[1120px] px-5 py-10">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-[12px] uppercase tracking-[0.08em] text-white/45">
              Hiring Workspace
            </p>
            <h1 className="mt-1 text-[28px] font-medium tracking-[-0.03em]">
              Open Requisitions
            </h1>
          </div>

          <div className="flex items-center gap-2.5">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="orbit-select h-9"
            >
              <option value="">All statuses</option>
              <option value="open">Open</option>
              <option value="closed">Closed</option>
              <option value="archived">Archived</option>
            </select>

            {canManageJobs && (
              <button
                onClick={() => setShowCreate(true)}
                className="orbit-btn-solid h-9 gap-1.5"
              >
                <Plus className="h-3.5 w-3.5" />
                New job
              </button>
            )}
          </div>
        </div>

        {error && (
          <div className="mt-6 rounded-[12px] border border-rose-400/35 bg-rose-400/10 px-4 py-3 text-sm text-rose-200">
            {error}
          </div>
        )}

        {loading ? (
          <div className="mt-10 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="orbit-glass h-40 animate-pulse rounded-2xl p-6"
              />
            ))}
          </div>
        ) : jobs.length === 0 ? (
          <div className="orbit-glass mt-10 rounded-2xl p-12 text-center">
            <Briefcase className="mx-auto h-7 w-7 text-white/40" />
            <h2 className="mt-3 text-[16px] font-medium">No jobs yet</h2>
            <p className="mt-1 text-[13px] text-white/50">
              Create your first job posting to start screening resumes asynchronously.
            </p>
          </div>
        ) : (
          <div className="mt-8 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {jobs.map((job) => (
              <Link
                key={job.id}
                href={`/jobs/${job.id}`}
                className="orbit-glass group flex flex-col justify-between rounded-2xl p-5 transition hover:border-white/30 hover:bg-white/[0.06]"
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[11px] font-medium uppercase tracking-[0.06em] text-white/45">
                      {job.department}
                    </span>
                    <span className="rounded-full border border-white/15 bg-white/[0.06] px-2 py-0.5 text-[10.5px] capitalize text-white/80">
                      {job.status}
                    </span>
                  </div>
                  <h2 className="mt-2.5 text-[16px] font-medium tracking-[-0.02em] group-hover:text-white">
                    {job.title}
                  </h2>
                  <p className="mt-2 line-clamp-2 text-[12.5px] leading-relaxed text-white/50">
                    {job.description}
                  </p>
                </div>

                <div className="mt-5 flex items-center justify-between border-t border-white/[0.08] pt-3 text-[12px] text-white/60">
                  <span className="inline-flex items-center gap-1.5">
                    <Users className="h-3.5 w-3.5" />
                    {job.candidate_count} candidate
                    {job.candidate_count === 1 ? "" : "s"}
                  </span>
                  <span className="text-white/45">
                    {job.mandatory_requirements.length} required
                  </span>
                </div>
              </Link>
            ))}
          </div>
        )}
      </main>

      {/* Create Job Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <div className="orbit-glass max-h-[90vh] w-full max-w-[580px] overflow-y-auto rounded-2xl bg-[#0a0a0c] p-6">
            <div className="flex items-center justify-between">
              <h2 className="text-[18px] font-medium tracking-[-0.02em]">
                Create Job Posting
              </h2>
              <button
                onClick={() => setShowCreate(false)}
                className="rounded-lg p-1 text-white/50 hover:bg-white/10 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <form onSubmit={handleCreateJob} className="mt-5 space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-[12px] text-white/70">
                    Job Title
                  </label>
                  <input
                    required
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    className="orbit-input"
                    placeholder="Senior Backend Engineer"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[12px] text-white/70">
                    Department
                  </label>
                  <input
                    required
                    value={department}
                    onChange={(e) => setDepartment(e.target.value)}
                    className="orbit-input"
                    placeholder="Engineering"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-[12px] text-white/70">
                  Description
                </label>
                <textarea
                  required
                  rows={3}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="orbit-input"
                  placeholder="Role overview, responsibilities, and team context..."
                />
              </div>

              <div>
                <label className="mb-1 block text-[12px] text-white/70">
                  Mandatory Requirements (one per line)
                </label>
                <textarea
                  rows={3}
                  value={mandatory}
                  onChange={(e) => setMandatory(e.target.value)}
                  className="orbit-input"
                  placeholder="5+ years Python experience&#10;Production FastAPI & PostgreSQL"
                />
              </div>

              <div>
                <label className="mb-1 block text-[12px] text-white/70">
                  Preferred Qualifications (one per line)
                </label>
                <textarea
                  rows={2}
                  value={preferred}
                  onChange={(e) => setPreferred(e.target.value)}
                  className="orbit-input"
                  placeholder="pgvector or vector databases&#10;Celery / Redis experience"
                />
              </div>

              <div>
                <label className="mb-1 block text-[12px] text-white/70">
                  Automatic Disqualifiers (one per line)
                </label>
                <textarea
                  rows={2}
                  value={disqualifiers}
                  onChange={(e) => setDisqualifiers(e.target.value)}
                  className="orbit-input"
                  placeholder="No authorization to work in region"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreate(false)}
                  className="orbit-btn-ghost"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={creating}
                  className="orbit-btn-solid"
                >
                  {creating ? "Creating..." : "Create job"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
