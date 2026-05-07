import { motion } from "framer-motion";
import { formatDuration } from "../utils/format";

export default function ScanSummary({ results }) {
  const total = results.length;
  const counts = { CRITICAL: 0, HIGH: 0, MEDIUM: 0, LOW: 0 };
  const avgScore = results.reduce((sum, result) => sum + (result.risk_score || 0), 0) / (total || 1);
  const batchMs = results.find((result) => result.batch_scan_ms)?.batch_scan_ms;
  const avgTime = results.reduce((sum, result) => sum + (result.performance_ms || 0), 0) / (total || 1);

  results.forEach((result) => {
    if (counts[result.risk_level] !== undefined) counts[result.risk_level]++;
  });

  const needsReview = counts.CRITICAL + counts.HIGH + counts.MEDIUM;

  return (
    <motion.div
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      className="card"
    >
      <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wider mb-4">
        Scan summary
      </h2>
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        <Stat label="Files scanned" value={total} colour="text-white" />
        <Stat label="Needs review" value={needsReview} colour="text-red-300" />
        <Stat label="Avg risk" value={`${Math.round(avgScore)}/100`} colour="text-amber-300" />
        <Stat label="Total time" value={formatDuration(batchMs)} colour="text-cyan-300" />
        <Stat label="Avg/file" value={formatDuration(avgTime)} colour="text-slate-200" />
      </div>
    </motion.div>
  );
}

function Stat({ label, value, colour }) {
  return (
    <div className="text-center">
      <p className={`text-2xl font-semibold font-mono ${colour}`}>{value}</p>
      <p className="text-xs text-slate-500 mt-1">{label}</p>
    </div>
  );
}
