import type {
  DashboardOverview,
  LakeSnapshot,
  PipelineRun,
  Story,
} from "@/types/api";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    cache: "no-store",
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    throw new Error(`API ${res.status}: ${res.statusText}`);
  }
  return (await res.json()) as T;
}

export function fetchOverview(): Promise<DashboardOverview> {
  return apiFetch<DashboardOverview>("/api/overview");
}

export function fetchSnapshots(): Promise<{ count: number; snapshots: LakeSnapshot[] }> {
  return apiFetch<{ count: number; snapshots: LakeSnapshot[] }>("/api/lake/snapshots");
}

export function fetchStories(params: {
  search: string;
  category: string;
  sortBy: string;
  order?: "asc" | "desc";
  limit?: number;
}): Promise<{ count: number; items: Story[] }> {
  const qs = new URLSearchParams({
    search: params.search.trim(),
    category: params.category,
    sort_by: params.sortBy,
    order: params.order ?? "desc",
    limit: String(params.limit ?? 150),
  });
  return apiFetch<{ count: number; items: Story[] }>(`/api/stories?${qs.toString()}`);
}

export function triggerPipelineRun(
  mode: "live" | "replay",
  limit = 35
): Promise<PipelineRun> {
  return apiFetch<PipelineRun>("/api/pipeline/run", {
    method: "POST",
    body: JSON.stringify({ mode, limit }),
  });
}
