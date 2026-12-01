"use client";
// The workspace being looked at (name, campaigns, channels, follow-up timing), loaded once and shared.
import useSWR from "swr";
import { ApiError, fetcher, switchWorkspace } from "@/lib/api";
import type { WorkspaceInfo } from "@/lib/types";

export function useWorkspace() {
  const { data, error } = useSWR<WorkspaceInfo>("/api/workspace", fetcher, {
    onError: (e) => {                                  // a workspace that no longer exists: back to the first one
      if (e instanceof ApiError && e.status === 404 && e.message.startsWith("No workspace")) {
        try { window.localStorage.removeItem("haim_workspace"); } catch { /* ignore */ }
        switchWorkspace("");
      }
    },
  });
  return { ws: data, error };
}
