import type {
  LatestSignalsResponse,
  ReviewSyncStartRequest,
  ReviewSyncStartResponse,
  ReviewSyncTaskResponse,
  ReviewTradeLegsResponse,
  ReviewTradesResponse,
  ScanRequest,
  ScanResponse,
  StrategiesResponse,
} from "../types";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed with status ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export function fetchStrategies() {
  return request<StrategiesResponse>("/strategies");
}

export function fetchLatestSignals() {
  return request<LatestSignalsResponse>("/signals/latest");
}

export function runScan(payload: ScanRequest) {
  return request<ScanResponse>("/scan", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchReviewTrades(params?: {
  days?: number;
  symbol?: string | null;
  position_side?: string | null;
}) {
  const search = new URLSearchParams();

  if (params?.days != null) {
    search.set("days", String(params.days));
  }

  if (params?.symbol) {
    search.set("symbol", params.symbol);
  }

  if (params?.position_side) {
    search.set("position_side", params.position_side);
  }

  const query = search.toString();
  return request<ReviewTradesResponse>(
    `/review/trades${query ? `?${query}` : ""}`,
  );
}

export function fetchReviewTradeLegs(completedTradeId: string) {
  return request<ReviewTradeLegsResponse>(
    `/review/trades/${encodeURIComponent(completedTradeId)}/legs`,
  );
}

export function startReviewSync(payload: ReviewSyncStartRequest) {
  return request<ReviewSyncStartResponse>("/review/sync/start", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchReviewSyncTask(taskId: string) {
  return request<ReviewSyncTaskResponse>(`/review/sync/${taskId}`);
}
