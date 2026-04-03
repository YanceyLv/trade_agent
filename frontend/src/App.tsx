import { startTransition, useEffect, useState } from "react";
import { ConsoleLayout } from "./components/ConsoleLayout";
import { ControlPanel, type ScanFormState } from "./components/ControlPanel";
import { LatestScanPanel } from "./components/LatestScanPanel";
import { ReviewSyncDebugPanel } from "./components/ReviewSyncDebugPanel";
import { SignalTable } from "./components/SignalTable";
import { StrategyStudioPlaceholder } from "./components/StrategyStudioPlaceholder";
import { fetchLatestSignals, fetchStrategies, runScan } from "./lib/api";
import type { ScanResponse, StrategyInfo } from "./types";

type WorkspaceView = "review" | "signals" | "strategy";

const defaultForm: ScanFormState = {
  strategy: "ema_rsi_atr",
  timeframe: "15m",
  confirmation_timeframe: "1h",
  volume_threshold: 100000000,
  kline_limit: 100,
};

const navigationItems: Array<{
  id: WorkspaceView;
  label: string;
}> = [
  { id: "review", label: "交易复盘" },
  { id: "signals", label: "信号检测" },
  { id: "strategy", label: "策略生成" },
];

function SignalDetectionWorkspace(props: {
  strategies: StrategyInfo[];
  form: ScanFormState;
  latestResult: ScanResponse | null;
  activeResult: ScanResponse | null;
  loading: boolean;
  onChange: (field: keyof ScanFormState, value: string | number) => void;
  onSubmit: () => void;
}) {
  return (
    <div className="workspace-stack">
      <div className="workspace-grid">
        <div className="workspace-main">
          <ControlPanel
            strategies={props.strategies}
            form={props.form}
            loading={props.loading}
            onChange={props.onChange}
            onSubmit={props.onSubmit}
          />
          <SignalTable result={props.activeResult} />
        </div>
        <LatestScanPanel latest={props.latestResult} />
      </div>
    </div>
  );
}

function ReviewWorkspace() {
  return (
    <div className="workspace-stack">
      <ReviewSyncDebugPanel />
    </div>
  );
}

export default function App() {
  const [activeView, setActiveView] = useState<WorkspaceView>("review");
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

  function handleSelectView(view: string) {
    setActiveView(view as WorkspaceView);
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

  let content = <ReviewWorkspace />;
  if (activeView === "signals") {
    content = (
      <SignalDetectionWorkspace
        strategies={strategies}
        form={form}
        latestResult={latestResult}
        activeResult={activeResult}
        loading={loading}
        onChange={handleChange}
        onSubmit={handleSubmit}
      />
    );
  } else if (activeView === "strategy") {
    content = <StrategyStudioPlaceholder />;
  }

  return (
    <ConsoleLayout
      systemName="交易中枢"
      systemTagline="Trade Nexus"
      navigationItems={navigationItems}
      activeView={activeView}
      onSelect={handleSelectView}
      error={error}
    >
      {content}
    </ConsoleLayout>
  );
}
