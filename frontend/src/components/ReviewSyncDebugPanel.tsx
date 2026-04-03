import { useEffect, useMemo, useRef, useState } from "react";
import {
  fetchReviewSyncTask,
  fetchReviewTradeLegs,
  fetchReviewTrades,
  startReviewSync,
} from "../lib/api";
import type {
  ReviewSyncTaskResponse,
  ReviewTradeLegResponse,
  ReviewTradeResponse,
} from "../types";

const DEFAULT_BATCH_SIZE = 50;
const DEFAULT_LIST_WIDTH = 320;

function formatDateTime(value: string | null | undefined) {
  if (!value) {
    return "-";
  }

  return new Date(value).toLocaleString();
}

function formatNumber(value: number | null | undefined, digits = 2) {
  if (value == null || Number.isNaN(value)) {
    return "-";
  }

  return value.toLocaleString(undefined, {
    minimumFractionDigits: 0,
    maximumFractionDigits: digits,
  });
}

function getPnlClass(value: number) {
  if (value > 0) {
    return "is-positive";
  }

  if (value < 0) {
    return "is-negative";
  }

  return "is-neutral";
}

export function ReviewSyncDebugPanel() {
  const [task, setTask] = useState<ReviewSyncTaskResponse | null>(null);
  const [listWidth, setListWidth] = useState(DEFAULT_LIST_WIDTH);
  const [isResizing, setIsResizing] = useState(false);
  const [loading, setLoading] = useState(false);
  const [syncError, setSyncError] = useState<string | null>(null);
  const [tradesError, setTradesError] = useState<string | null>(null);
  const [legsError, setLegsError] = useState<string | null>(null);
  const [tradesLoading, setTradesLoading] = useState(false);
  const [legsLoading, setLegsLoading] = useState(false);
  const [trades, setTrades] = useState<ReviewTradeResponse[]>([]);
  const [selectedTradeId, setSelectedTradeId] = useState<string | null>(null);
  const [legs, setLegs] = useState<ReviewTradeLegResponse[]>([]);
  const [lastReloadedTaskId, setLastReloadedTaskId] = useState<string | null>(
    null,
  );
  const workspaceRef = useRef<HTMLDivElement | null>(null);

  const selectedTrade = useMemo(
    () => trades.find((trade) => trade.trade_id === selectedTradeId) ?? null,
    [selectedTradeId, trades],
  );

  async function loadTrades(preferredTradeId?: string | null) {
    setTradesLoading(true);
    setTradesError(null);

    try {
      const payload = await fetchReviewTrades({ days: 7 });
      setTrades(payload.trades);

      const nextTradeId =
        preferredTradeId &&
        payload.trades.some((trade) => trade.trade_id === preferredTradeId)
          ? preferredTradeId
          : (payload.trades[0]?.trade_id ?? null);

      setSelectedTradeId(nextTradeId);
    } catch (loadError) {
      setTradesError(
        loadError instanceof Error ? loadError.message : "订单列表加载失败。",
      );
      setTrades([]);
      setSelectedTradeId(null);
    } finally {
      setTradesLoading(false);
    }
  }

  useEffect(() => {
    void loadTrades();
  }, []);

  useEffect(() => {
    if (!task) {
      return;
    }

    if (task.status === "success" || task.status === "failed") {
      return;
    }

    const timer = window.setInterval(async () => {
      try {
        const latestTask = await fetchReviewSyncTask(task.task_id);
        setTask(latestTask);
      } catch (pollError) {
        setSyncError(
          pollError instanceof Error ? pollError.message : "同步进度查询失败。",
        );
      }
    }, 1500);

    return () => {
      window.clearInterval(timer);
    };
  }, [task]);

  useEffect(() => {
    if (task?.status !== "success") {
      return;
    }

    if (lastReloadedTaskId === task.task_id) {
      return;
    }

    setLastReloadedTaskId(task.task_id);
    void loadTrades(selectedTradeId);
  }, [lastReloadedTaskId, selectedTradeId, task]);

  useEffect(() => {
    if (!selectedTradeId) {
      setLegs([]);
      setLegsError(null);
      return;
    }

    const activeTradeId = selectedTradeId;
    let cancelled = false;

    async function loadLegs() {
      setLegsLoading(true);
      setLegsError(null);

      try {
        const payload = await fetchReviewTradeLegs(activeTradeId);
        if (!cancelled) {
          setLegs(payload.legs);
        }
      } catch (loadError) {
        if (!cancelled) {
          setLegsError(
            loadError instanceof Error
              ? loadError.message
              : "Trade legs 加载失败。",
          );
          setLegs([]);
        }
      } finally {
        if (!cancelled) {
          setLegsLoading(false);
        }
      }
    }

    void loadLegs();

    return () => {
      cancelled = true;
    };
  }, [selectedTradeId]);

  useEffect(() => {
    if (!isResizing) {
      return;
    }

    function handleMouseMove(event: MouseEvent) {
      const workspace = workspaceRef.current;
      if (!workspace) {
        return;
      }

      const bounds = workspace.getBoundingClientRect();
      const nextWidth = event.clientX - bounds.left;
      const maxWidth = Math.max(DEFAULT_LIST_WIDTH, bounds.width - 360);

      setListWidth(Math.min(Math.max(DEFAULT_LIST_WIDTH, nextWidth), maxWidth));
    }

    function handleMouseUp() {
      setIsResizing(false);
    }

    document.body.style.cursor = "col-resize";
    document.body.style.userSelect = "none";
    window.addEventListener("mousemove", handleMouseMove);
    window.addEventListener("mouseup", handleMouseUp);

    return () => {
      document.body.style.cursor = "";
      document.body.style.userSelect = "";
      window.removeEventListener("mousemove", handleMouseMove);
      window.removeEventListener("mouseup", handleMouseUp);
    };
  }, [isResizing]);

  async function handleStartSync() {
    setLoading(true);
    setSyncError(null);

    try {
      const startResult = await startReviewSync({
        batch_size: DEFAULT_BATCH_SIZE,
      });

      setTask({
        task_id: startResult.task_id,
        status: startResult.status,
        batch_size: startResult.batch_size,
        total_batches: 0,
        processed_batches: 0,
        total_symbols: 0,
        processed_symbols: 0,
        total_fills: 0,
        inserted_trade_fills_count: 0,
        inserted_completed_trades_count: 0,
        inserted_trade_legs_count: 0,
        inserted_trade_leg_fills_count: 0,
        message: startResult.message,
        started_at: startResult.started_at,
        finished_at: startResult.finished_at,
      });
    } catch (startError) {
      setSyncError(
        startError instanceof Error ? startError.message : "启动同步任务失败。",
      );
    } finally {
      setLoading(false);
    }
  }

  const totalSymbols = task?.total_symbols ?? 0;
  const processedSymbols = task?.processed_symbols ?? 0;
  const progressPercent =
    totalSymbols > 0 ? Math.min(100, (processedSymbols / totalSymbols) * 100) : 0;
  const isSyncing =
    loading || task?.status === "pending" || task?.status === "running";

  return (
    <div className="review-page">
      <section className="section-shell review-sync-toolbar">
        <div className="review-sync-toolbar__header">
          <div className="review-sync-toolbar__copy">
            <p className="eyebrow">Sync</p>
            <h3>数据同步</h3>
            <p>同步最近一周 Binance 永续成交数据</p>
          </div>

          <div className="review-sync-toolbar__actions">
            <button
              type="button"
              onClick={handleStartSync}
              disabled={isSyncing}
              className="review-start-button"
            >
              {isSyncing ? "同步中..." : "开始同步"}
            </button>
            <span className="review-sync-status">{task?.status ?? "idle"}</span>
          </div>
        </div>

        {syncError ? <div className="error-banner">{syncError}</div> : null}

        <div className="review-progress-panel">
          <div className="review-progress-labels">
            <span>同步进度</span>
            <strong>
              {processedSymbols} / {totalSymbols}
            </strong>
          </div>
          <div className="review-progress-track" aria-hidden="true">
            <div
              className="review-progress-bar"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        </div>
      </section>

      <div
        ref={workspaceRef}
        className="review-workspace"
        style={{ gridTemplateColumns: `${listWidth}px 12px minmax(0, 1fr)` }}
      >
        <section className="section-shell review-index-panel">
          <div className="review-index-panel__head">
            <div>
              <p className="eyebrow">Orders</p>
              <h2>订单列表</h2>
            </div>
            <span className="review-panel-count">
              {tradesLoading ? "加载中..." : `${trades.length} 笔`}
            </span>
          </div>

          {tradesError ? <div className="error-banner">{tradesError}</div> : null}

          <div className="review-index-list">
            {tradesLoading ? (
              <div className="review-empty">正在加载订单列表...</div>
            ) : trades.length === 0 ? (
              <div className="review-empty">最近一周还没有可展示的订单。</div>
            ) : (
              trades.map((trade) => (
                <button
                  key={trade.trade_id}
                  type="button"
                  className={`review-index-item ${
                    selectedTradeId === trade.trade_id ? "is-active" : ""
                  }`}
                  onClick={() => setSelectedTradeId(trade.trade_id)}
                >
                  <div className="review-index-item__top">
                    <strong>{trade.symbol}</strong>
                    <span className={`review-pnl ${getPnlClass(trade.net_pnl)}`}>
                      {trade.net_pnl >= 0 ? "+" : ""}
                      {formatNumber(trade.net_pnl)}
                    </span>
                  </div>
                  <div className="review-index-item__mid">
                    <span>{trade.position_side}</span>
                    <span>{formatNumber(trade.closed_qty, 4)}</span>
                    <span>{trade.fills_count} fills</span>
                  </div>
                  <div className="review-index-item__time">
                    <span>{formatDateTime(trade.close_time)}</span>
                  </div>
                </button>
              ))
            )}
          </div>
        </section>

        <div
          className={`review-resizer ${isResizing ? "is-active" : ""}`}
          onMouseDown={() => setIsResizing(true)}
          role="separator"
          aria-orientation="vertical"
          aria-label="调整订单列表宽度"
          tabIndex={-1}
        >
          <span />
        </div>

        <section className="section-shell review-detail-panel">
          {selectedTrade ? (
            <div className="review-detail-stack">
              <section className="review-detail-hero">
                <h2>{selectedTrade.symbol}</h2>
                <span className="review-side-badge">
                  {selectedTrade.position_side}
                </span>
              </section>

              <section className="review-detail-section">
                <div className="review-subsection-head">
                  <p className="eyebrow">Overview</p>
                  <h3>交易概览</h3>
                </div>

                <div className="review-overview-grid">
                  <div>
                    <span>交易对</span>
                    <strong>{selectedTrade.symbol}</strong>
                  </div>
                  <div>
                    <span>仓位方向</span>
                    <strong>{selectedTrade.position_side}</strong>
                  </div>
                  <div>
                    <span>开仓时间</span>
                    <strong>{formatDateTime(selectedTrade.open_time)}</strong>
                  </div>
                  <div>
                    <span>平仓时间</span>
                    <strong>{formatDateTime(selectedTrade.close_time)}</strong>
                  </div>
                  <div>
                    <span>闭环数量</span>
                    <strong>{formatNumber(selectedTrade.closed_qty, 4)}</strong>
                  </div>
                  <div>
                    <span>成交条数</span>
                    <strong>{selectedTrade.fills_count}</strong>
                  </div>
                  <div>
                    <span>开仓均价</span>
                    <strong>{formatNumber(selectedTrade.open_avg_price, 4)}</strong>
                  </div>
                  <div>
                    <span>平仓均价</span>
                    <strong>{formatNumber(selectedTrade.close_avg_price, 4)}</strong>
                  </div>
                  <div>
                    <span>已实现盈亏</span>
                    <strong>{formatNumber(selectedTrade.realized_pnl)}</strong>
                  </div>
                  <div>
                    <span>净盈亏</span>
                    <strong>{formatNumber(selectedTrade.net_pnl)}</strong>
                  </div>
                  <div>
                    <span>手续费</span>
                    <strong>{formatNumber(selectedTrade.total_fee)}</strong>
                  </div>
                </div>
              </section>

              <section className="review-detail-section">
                <div className="review-subsection-head">
                  <p className="eyebrow">Trade Legs</p>
                  <h3>动作明细</h3>
                </div>

                {legsError ? <div className="error-banner">{legsError}</div> : null}

                <div className="review-legs-table">
                  <table>
                    <thead>
                      <tr>
                        <th>Sequence</th>
                        <th>Action</th>
                        <th>Executed</th>
                        <th>Qty</th>
                        <th>Avg Price</th>
                        <th>Realized PnL</th>
                        <th>Total Fee</th>
                      </tr>
                    </thead>
                    <tbody>
                      {legsLoading ? (
                        <tr>
                          <td colSpan={7} className="empty-row">
                            正在加载 trade legs...
                          </td>
                        </tr>
                      ) : legs.length === 0 ? (
                        <tr>
                          <td colSpan={7} className="empty-row">
                            当前交易还没有可展示的动作明细。
                          </td>
                        </tr>
                      ) : (
                        legs.map((leg) => (
                          <tr key={leg.leg_id}>
                            <td>{leg.sequence}</td>
                            <td>{leg.action_type}</td>
                            <td>{formatDateTime(leg.executed_at)}</td>
                            <td>{formatNumber(leg.qty, 4)}</td>
                            <td>{formatNumber(leg.avg_price, 4)}</td>
                            <td>{formatNumber(leg.realized_pnl)}</td>
                            <td>{formatNumber(leg.total_fee)}</td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </section>

              <section className="review-detail-section">
                <div className="review-subsection-head">
                  <p className="eyebrow">Replay Area</p>
                  <h3>K 线复盘区域</h3>
                </div>

                <div className="review-kline-grid">
                  <div className="review-placeholder-card">
                    <span>15m K 线区</span>
                    <strong>后续将展示开仓点、加仓点、减仓点、平仓点标注。</strong>
                  </div>
                  <div className="review-placeholder-card">
                    <span>1h K 线区</span>
                    <strong>后续将展示同一笔交易在中周期上的结构位置。</strong>
                  </div>
                  <div className="review-placeholder-card">
                    <span>4h K 线区</span>
                    <strong>后续将展示更大级别趋势背景与交易上下文。</strong>
                  </div>
                </div>
              </section>

              <section className="review-detail-section">
                <div className="review-subsection-head">
                  <p className="eyebrow">Review Notes</p>
                  <h3>复盘文字分析区域</h3>
                </div>

                <div className="review-placeholder-card review-placeholder-card--wide">
                  <span>分析占位</span>
                  <strong>
                    后续这里可扩展为交易过程复盘、策略执行评价、风险控制总结与结构化文字分析。
                  </strong>
                </div>
              </section>
            </div>
          ) : (
            <div className="review-empty review-empty--detail">
              请先从左侧选择一笔订单，右侧将展示复盘内容。
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
