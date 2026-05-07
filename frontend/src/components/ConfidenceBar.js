import { motion } from "framer-motion";

const colours = {
  CRITICAL: "#f87171",
  HIGH: "#f87171",
  MEDIUM: "#fbbf24",
  LOW: "#67e8f9",
};

export default function ConfidenceBar({ score, level, label }) {
  const colour = colours[level] || "#64748b";

  return (
    <div className="space-y-1">
      <div className="flex justify-between text-xs text-slate-400">
        <span>{label || "Risk score"}</span>
        <span className="font-mono font-medium text-slate-200">{score}/100</span>
      </div>
      <div className="h-2 bg-slate-800 rounded-full overflow-hidden">
        <motion.div
          className="h-full rounded-full"
          style={{ backgroundColor: colour }}
          initial={{ width: 0 }}
          animate={{ width: `${score}%` }}
          transition={{ duration: 0.45, ease: "easeOut" }}
        />
      </div>
    </div>
  );
}
