"use client";
// Page filters kept in the address bar (?market=IN&stage=Raw Lead&q=…), so a filtered view can be
// bookmarked and the Dashboard's "Open" buttons can link straight to it.
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useCallback } from "react";

export function useFilters() {
  const params = useSearchParams();
  const router = useRouter();
  const path = usePathname();
  const get = (key: string) => params.get(key) || "";
  const set = useCallback((changes: Record<string, string | null>) => {
    const next = new URLSearchParams(params.toString());
    for (const [k, v] of Object.entries(changes)) {
      if (v) next.set(k, v); else next.delete(k);
    }
    const qs = next.toString();
    router.replace(qs ? `${path}?${qs}` : path, { scroll: false });
  }, [params, router, path]);
  return { get, set };
}
