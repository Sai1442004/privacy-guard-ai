import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import ScanResultCard from "../components/ScanResultCard";
import ScanSummary from "../components/ScanSummary";

export default function Results() {
  const [results, setResults] = useState(null);

  useEffect(() => {
    const raw = sessionStorage.getItem("scan_results");
    if (raw) {
      try {
        setResults(JSON.parse(raw));
      } catch {
        setResults([]);
      }
    }
  }, []);

  if (results === null) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-20 text-center space-y-4">
        <p className="text-slate-400">No results are available yet.</p>
        <Link to="/scan" className="btn-primary inline-block">
          Start a scan
        </Link>
      </div>
    );
  }

  if (results.length === 0) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-20 text-center">
        <p className="text-slate-400">The scan completed without results.</p>
        <Link to="/scan" className="btn-primary mt-4 inline-block">Back to scan</Link>
      </div>
    );
  }

  return (
    <div className="max-w-3xl mx-auto px-4 py-12 space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white">Results</h1>
          <p className="text-slate-400 text-sm mt-1">
            {results.length} image{results.length !== 1 ? "s" : ""} reviewed
          </p>
        </div>
        <Link to="/scan" className="btn-ghost text-sm">New scan</Link>
      </div>

      <ScanSummary results={results} />

      <div className="space-y-5">
        {results.map((result) => (
          <ScanResultCard
            key={result.file_id}
            result={result}
            filePreview={result.previewUrl}
          />
        ))}
      </div>

      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        className="text-center pt-4"
      >
        <Link to="/scan" className="btn-primary">Scan more images</Link>
      </motion.div>
    </div>
  );
}
