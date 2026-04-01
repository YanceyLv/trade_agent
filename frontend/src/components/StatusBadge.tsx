type StatusBadgeProps = {
  value: string;
};

const toneMap: Record<string, string> = {
  偏多: "status-badge status-badge--bullish",
  偏空: "status-badge status-badge--bearish",
  观望: "status-badge status-badge--neutral",
};

export function StatusBadge({ value }: StatusBadgeProps) {
  return <span className={toneMap[value] ?? toneMap["观望"]}>{value}</span>;
}
