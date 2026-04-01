import type { ScanResponse } from "../types";
import { StatusBadge } from "./StatusBadge";

type SignalTableProps = {
  result: ScanResponse | null;
};

export function SignalTable({ result }: SignalTableProps) {
  if (!result) {
    return (
      <section className="table-shell section-shell">
        <div className="section-head">
          <p className="eyebrow">Signal Board</p>
          <h2>信号结果</h2>
          <p className="section-copy">
            执行扫描后，这里会展示符合条件的最新交易信号。
          </p>
        </div>
      </section>
    );
  }

  return (
    <section className="table-shell section-shell">
      <div className="section-head">
        <p className="eyebrow">Signal Board</p>
        <h2>信号结果</h2>
        <p className="section-copy">
          当前返回 {result.signal_count} 条有效信号，来自 {result.universe_size}{" "}
          个候选交易对。
        </p>
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>交易对</th>
              <th>信号</th>
              <th>周期</th>
              <th>收盘价</th>
              <th>时间</th>
              <th>原因</th>
            </tr>
          </thead>
          <tbody>
            {result.signals.length > 0 ? (
              result.signals.map((signal) => (
                <tr key={`${signal.symbol}-${signal.timestamp}-${signal.signal}`}>
                  <td>{signal.symbol}</td>
                  <td>
                    <StatusBadge value={signal.signal} />
                  </td>
                  <td>{signal.timeframe}</td>
                  <td>{signal.close?.toFixed(4) ?? "-"}</td>
                  <td>
                    {signal.timestamp
                      ? new Date(signal.timestamp).toLocaleString()
                      : "-"}
                  </td>
                  <td>{signal.reason}</td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan={6} className="empty-row">
                  本次扫描没有命中有效信号。
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
