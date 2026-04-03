import type { StrategyInfo } from "../types";

export type ScanFormState = {
  strategy: string;
  timeframe: string;
  confirmation_timeframe: string;
  volume_threshold: number;
  kline_limit: number;
};

type ControlPanelProps = {
  strategies: StrategyInfo[];
  form: ScanFormState;
  loading: boolean;
  onChange: (field: keyof ScanFormState, value: string | number) => void;
  onSubmit: () => void;
};

const timeframeOptions = ["5m", "15m", "30m", "1h", "4h"];

export function ControlPanel({
  strategies,
  form,
  loading,
  onChange,
  onSubmit,
}: ControlPanelProps) {
  return (
    <section className="control-panel section-shell">
      <div className="section-head">
        <p className="eyebrow">Manual Scan</p>
        <h2>策略与扫描参数</h2>
        <p className="section-copy">
          当前先保留手动扫描工作流，定时任务和更复杂的自动化会在后续阶段接入。
        </p>
      </div>

      <div className="form-grid">
        <label>
          <span>策略选择</span>
          <select
            value={form.strategy}
            onChange={(event) => onChange("strategy", event.target.value)}
          >
            {strategies.map((strategy) => (
              <option key={strategy.name} value={strategy.name}>
                {strategy.display_name}
              </option>
            ))}
          </select>
        </label>

        <label>
          <span>主周期</span>
          <select
            value={form.timeframe}
            onChange={(event) => onChange("timeframe", event.target.value)}
          >
            {timeframeOptions.map((timeframe) => (
              <option key={timeframe} value={timeframe}>
                {timeframe}
              </option>
            ))}
          </select>
        </label>

        <label>
          <span>确认周期</span>
          <select
            value={form.confirmation_timeframe}
            onChange={(event) =>
              onChange("confirmation_timeframe", event.target.value)
            }
          >
            {timeframeOptions.map((timeframe) => (
              <option key={timeframe} value={timeframe}>
                {timeframe}
              </option>
            ))}
          </select>
        </label>

        <label>
          <span>成交额门槛</span>
          <input
            type="number"
            min={1}
            step={1000000}
            value={form.volume_threshold}
            onChange={(event) =>
              onChange("volume_threshold", Number(event.target.value))
            }
          />
        </label>

        <label>
          <span>K线数量</span>
          <input
            type="number"
            min={30}
            max={1000}
            value={form.kline_limit}
            onChange={(event) =>
              onChange("kline_limit", Number(event.target.value))
            }
          />
        </label>
      </div>

      <div className="action-row">
        <button type="button" onClick={onSubmit} disabled={loading}>
          {loading ? "扫描中..." : "开始扫描"}
        </button>
        <p className="action-hint">
          扫描完成后，这里会更新当前批次的有效信号以及最近一次快照摘要。
        </p>
      </div>
    </section>
  );
}
