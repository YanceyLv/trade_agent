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

export type ReviewTradeResponse = {
  trade_id: string;
  symbol: string;
  position_side: string;
  open_time: string;
  close_time: string;
  duration_seconds: number;
  closed_qty: number;
  open_avg_price: number;
  close_avg_price: number;
  realized_pnl: number;
  total_fee: number;
  net_pnl: number;
  fills_count: number;
  legs_count?: number;
};

export type ReviewTradesResponse = {
  days: number;
  symbol: string | null;
  position_side: string | null;
  count: number;
  trades: ReviewTradeResponse[];
};

export type ReviewTradeLegResponse = {
  leg_id: string;
  completed_trade_id: string;
  symbol: string;
  position_side: string;
  action_type: string;
  executed_at: string;
  qty: number;
  avg_price: number;
  realized_pnl: number;
  total_fee: number;
  sequence: number;
  fills_count: number;
};

export type ReviewTradeLegsResponse = {
  completed_trade_id: string;
  count: number;
  legs: ReviewTradeLegResponse[];
};

export type ReviewSyncStartRequest = {
  batch_size: number;
};

export type ReviewSyncStartResponse = {
  task_id: string;
  status: string;
  message: string;
  batch_size: number;
  started_at: string | null;
  finished_at: string | null;
};

export type ReviewSyncTaskResponse = {
  task_id: string;
  status: string;
  batch_size: number;
  total_batches: number;
  processed_batches: number;
  total_symbols: number;
  processed_symbols: number;
  total_fills: number;
  inserted_trade_fills_count: number;
  inserted_completed_trades_count: number;
  inserted_trade_legs_count: number;
  inserted_trade_leg_fills_count: number;
  message: string;
  started_at: string | null;
  finished_at: string | null;
};
