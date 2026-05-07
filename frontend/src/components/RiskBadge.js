import { riskDisplayLabel } from "../utils/format";

export default function RiskBadge({ level }) {
  const styles = {
    CRITICAL: "risk-badge-critical",
    HIGH: "risk-badge-high",
    MEDIUM: "risk-badge-medium",
    LOW: "risk-badge-low",
    UNKNOWN: "bg-slate-800 text-slate-400 border border-slate-700 px-3 py-1 rounded-full text-xs font-medium",
  };

  return (
    <span className={styles[level] || styles.UNKNOWN}>
      {riskDisplayLabel(level)}
    </span>
  );
}
