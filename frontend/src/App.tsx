import { startTransition, useEffect, useState } from "react";
import { ControlPanel, type ScanFormState } from "./components/ControlPanel";
import { LatestScanPanel } from "./components/LatestScanPanel";
import { SignalTable } from "./components/SignalTable";
import { fetchLatestSignals, fetchStrategies, runScan } from "./lib/api";
import type { ScanResponse, StrategyInfo } from "./types";

const defaultForm: ScanFormState = {
  strategy: "ema_rsi_atr",
  timeframe: "15m",
  confirmation_timeframe: "1h",
  volume_threshold: 100000000,
  kline_limit: 100,
};

export default function App() {
  const [strategies, setStrategies] = useState<StrategyInfo[]>([]);
  const [form, setForm] = useState<ScanFormState>(defaultForm);
  const [latestResult, setLatestResult] = useState<ScanResponse | null>(null);
  const [activeResult, setActiveResult] = useState<ScanResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function bootstrap() {
      try {
        const [strategiesPayload, latestPayload] = await Promise.all([
          fetchStrategies(),
          fetchLatestSignals(),
        ]);

        startTransition(() => {
          setStrategies(strategiesPayload.strategies);
          setForm((current) => ({
            ...current,
            strategy: strategiesPayload.active_strategy,
          }));
          setLatestResult(latestPayload.latest);
          setActiveResult(latestPayload.latest);
        });
      } catch (fetchError) {
        setError(
          fetchError instanceof Error
            ? fetchError.message
            : "初始化页面时加载失败。",
        );
      }
    }

    void bootstrap();
  }, []);

  function handleChange(field: keyof ScanFormState, value: string | number) {
    setForm((current) => ({
      ...current,
      [field]: value,
    }));
  }

  async function handleSubmit() {
    setLoading(true);
    setError(null);

    try {
      const result = await runScan(form);

      startTransition(() => {
        setActiveResult(result);
        setLatestResult(result);
      });
    } catch (scanError) {
      setError(
        scanError instanceof Error ? scanError.message : "扫描请求执行失败。",
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <header className="hero">
        <div>
          <p className="eyebrow">Trade Agent</p>
          <h1>策略扫描控制台</h1>
        </div>
        <p className="hero-copy">
          保留现有 Python 扫描链路，在此基础上接入 API 服务和前端操作台，
          先完成手动扫描与结果展示，再继续扩展调度能力。
        </p>
      </header>

      {error ? <div className="error-banner">{error}</div> : null}

      <main className="workspace">
        <div className="workspace-main">
          <ControlPanel
            strategies={strategies}
            form={form}
            loading={loading}
            onChange={handleChange}
            onSubmit={handleSubmit}
          />
          <SignalTable result={activeResult} />
        </div>

        <LatestScanPanel latest={latestResult} />
      </main>
    </div>
  );
}
