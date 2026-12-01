"use client";
// Runs a background job (enrichment, drafts) and follows it until it's done.
import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api";
import type { Job } from "./types";

export function useJob(onDone?: (job: Job) => void) {
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState<string | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const doneRef = useRef(onDone);
  doneRef.current = onDone;

  const follow = useCallback((jobId: number) => {
    const tick = async () => {
      try {
        const j = await api.get<Job>(`/api/jobs/${jobId}`);
        setJob(j);
        if (j.status === "done" || j.status === "failed") {
          doneRef.current?.(j);
          return;
        }
      } catch (e) {
        setError((e as Error).message);
        return;
      }
      timer.current = setTimeout(tick, 1500);
    };
    tick();
  }, []);

  const start = useCallback(async (path: string, body?: unknown) => {
    setError(null);
    setJob({ id: 0, kind: "", status: "queued", progress: "Waiting for the worker…", result: null, error: null });
    try {
      const { job_id } = await api.post<{ job_id: number }>(path, body);
      follow(job_id);
    } catch (e) {
      setJob(null);
      setError((e as Error).message);
    }
  }, [follow]);

  useEffect(() => () => { if (timer.current) clearTimeout(timer.current); }, []);
  const busy = !!job && (job.status === "queued" || job.status === "running");
  return { job, busy, error, start, clear: () => setJob(null) };
}
