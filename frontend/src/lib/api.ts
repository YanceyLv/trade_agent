import type {
  LatestSignalsResponse,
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
