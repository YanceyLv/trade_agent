import type { ScanResponse } from "../types";

type LatestScanPanelProps = {
  latest: ScanResponse | null;
};

export function LatestScanPanel({ latest }: LatestScanPanelProps) {
  return (
    <aside className="latest-panel section-shell">
      <div className="section-head">
        <p className="eyebrow">Latest Snapshot</p>
        <h2>最近一次扫描</h2>
      </div>

      {latest ? (
        <dl className="summary-list">
          <div>
            <dt>扫描时间</dt>
            <dd>{new Date(latest.scanned_at).toLocaleString()}</dd>
          </div>
          <div>
            <dt>启用策略</dt>
            <dd>{latest.settings.strategy}</dd>
          </div>
          <div>
            <dt>周期组合</dt>
            <dd>
              {latest.settings.timeframe} /{" "}
              {latest.settings.confirmation_timeframe}
            </dd>
          </div>
          <div>
            <dt>扫描币种数</dt>
            <dd>{latest.universe_size}</dd>
          </div>
          <div>
            <dt>命中信号数</dt>
            <dd>{latest.signal_count}</dd>
          </div>
        </dl>
      ) : (
        <p className="empty-copy">
          还没有扫描记录。你可以先在左侧配置策略并执行一次手动扫描。
        </p>
      )}

      <div className="schedule-placeholder">
        <p className="eyebrow">Scheduler</p>
        <h3>调度能力预留</h3>
        <p>
          后续可以在这里接入定时触发、运行历史和任务开关。当前阶段先聚焦手动检测链路。
        </p>
      </div>
    </aside>
  );
}
