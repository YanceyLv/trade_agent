export type StrategyInfo = {
  name: string;
  display_name: string;
  description: string;
};

export type StrategiesResponse = {
  active_strategy: string;
  strategies: StrategyInfo[];
};

export type ScanRequest = {
  strategy: string;
  timeframe: string;
  confirmation_timeframe: string;
  volume_threshold: number;
  kline_limit: number;
};

export type ScanSettings = {
  strategy: string;
  timeframe: string;
  confirmation_timeframe: string;
  volume_threshold: number;
  kline_limit: number;
};

export type SignalRecord = {
  symbol: string;
  timeframe: string;
  timestamp: string | null;
  close: number | null;
  signal: string;
  reason: string;
  signals?: Record<string, SignalRecord>;
};

export type ScanResponse = {
  run_id: string;
  scanned_at: string;
  settings: ScanSettings;
  universe_size: number;
  signal_count: number;
  signals: SignalRecord[];
};

export type LatestSignalsResponse = {
  has_data: boolean;
  latest: ScanResponse | null;
};
