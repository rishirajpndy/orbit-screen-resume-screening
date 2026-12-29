"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ShieldCheck } from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { OrbitBackdrop } from "@/components/OrbitBackdrop";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { AuditLog, PaginatedResponse } from "@/types";

export default function AuditLogsPage() {
  const { user, loading: authLoading } = useAuth();
  const router = useRouter();

  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [actionFilter, setActionFilter] = useState("");
  const [entityFilter, setEntityFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadLogs = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const qs = new URLSearchParams({ page: "1", page_size: "50" });
      if (actionFilter) qs.set("action", actionFilter);
      if (entityFilter) qs.set("entity_type", entityFilter);
      const data = await apiFetch<PaginatedResponse<AuditLog>>(
        `/audit-logs?${qs.toString()}`
      );
      setLogs(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load audit logs.");
    } finally {
      setLoading(false);
    }
  }, [actionFilter, entityFilter]);

  useEffect(() => {
    if (!authLoading && !user) {
      router.replace("/login");
      return;
    }
    if (user) {
      if (user.role !== "admin") {
        setError("Admin role is required to view the audit trail.");
        setLoading(false);
        return;
      }
      loadLogs();
    }
  }, [authLoading, user, router, loadLogs]);

  return (
    <div className="relative min-h-screen bg-black text-white">
      <OrbitBackdrop subtle />
      <Navbar />

      <main className="relative z-10 mx-auto max-w-[1120px] px-5 py-10">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-[0.08em] text-white/45">
              <ShieldCheck className="h-3.5 w-3.5" />
              Immutable Compliance Log
            </p>
            <h1 className="mt-1 text-[28px] font-medium tracking-[-0.03em]">
              Audit Trail
            </h1>
          </div>

          <div className="flex items-center gap-2">
            <input
              value={actionFilter}
              onChange={(e) => setActionFilter(e.target.value)}
              placeholder="Filter action..."
              className="orbit-select w-40"
            />
            <select
              value={entityFilter}
              onChange={(e) => setEntityFilter(e.target.value)}
              className="orbit-select"
            >
              <option value="">All entities</option>
              <option value="job">Job</option>
              <option value="candidate">Candidate</option>
              <option value="user">User</option>
            </select>
          </div>
        </div>

        {error && (
          <div className="mt-6 rounded-[12px] border border-rose-400/35 bg-rose-400/10 px-4 py-3 text-sm text-rose-200">
            {error}
          </div>
        )}

        <div className="orbit-glass mt-6 overflow-x-auto rounded-2xl">
          <table className="w-full min-w-[780px] text-left text-[12.5px]">
            <thead className="border-b border-white/[0.08] text-[11px] uppercase tracking-[0.06em] text-white/45">
              <tr>
                <th className="px-4 py-3.5 font-medium">Timestamp</th>
                <th className="px-4 py-3.5 font-medium">Actor</th>
                <th className="px-4 py-3.5 font-medium">Action</th>
                <th className="px-4 py-3.5 font-medium">Entity</th>
                <th className="px-4 py-3.5 font-medium">IP</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.06]">
              {loading ? (
                <tr>
                  <td colSpan={5} className="px-4 py-10 text-center text-white/45">
                    Loading audit events...
                  </td>
                </tr>
              ) : logs.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-10 text-center text-white/45">
                    No audit events found.
                  </td>
                </tr>
              ) : (
                logs.map((log) => (
                  <tr key={log.id} className="hover:bg-white/[0.03]">
                    <td className="px-4 py-3 font-mono text-[11.5px] text-white/60">
                      {new Date(log.timestamp).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 text-white/85">
                      {log.actor_email || "system"}
                    </td>
                    <td className="px-4 py-3">
                      <span className="rounded-md border border-white/15 bg-white/[0.06] px-2 py-0.5 font-mono text-[11px]">
                        {log.action}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-white/70">
                      {log.entity_type} ·{" "}
                      <span className="font-mono text-[11px] text-white/45">
                        {log.entity_id.slice(0, 8)}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-mono text-[11.5px] text-white/45">
                      {log.ip_address || "—"}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </main>
    </div>
  );
}
