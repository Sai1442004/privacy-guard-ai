import React, { useState, useCallback, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import DropZone from "../components/DropZone";
import { uploadImages, scanImages } from "../utils/api";
import { formatDuration } from "../utils/format";

export default function Scanner() {
  const navigate = useNavigate();

  const [files, setFiles] = useState([]);
  const [previews, setPreviews] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [progress, setProgress] = useState("");
  const [scanStart, setScanStart] = useState(null);
  const [elapsedMs, setElapsedMs] = useState(0);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!scanStart) return undefined;

    const timer = setInterval(() => {
      setElapsedMs(Date.now() - scanStart);
    }, 250);

    return () => clearInterval(timer);
  }, [scanStart]);

  const handleFilesAdded = useCallback((newFiles) => {
    setError(null);
    setFiles((prev) => [...prev, ...newFiles]);
    newFiles.forEach((file) => {
      const reader = new FileReader();
      reader.onload = (event) =>
        setPreviews((prev) => [...prev, { name: file.name, url: event.target.result }]);
      reader.readAsDataURL(file);
    });
  }, []);

  const removeFile = (index) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
    setPreviews((prev) => prev.filter((_, i) => i !== index));
  };

  const handleScan = async () => {
    if (!files.length) return;
    setError(null);

    try {
      setUploading(true);
      setScanStart(Date.now());
      setElapsedMs(0);
      setProgress("Uploading images...");

      const uploadData = await uploadImages(files);
      const fileIds = uploadData.uploaded.map((file) => file.id);
      setUploading(false);

      const idToPreview = {};
      uploadData.uploaded.forEach((file, index) => {
        idToPreview[file.id] = previews[index]?.url || null;
      });

      setScanning(true);
      setProgress(`Analyzing ${files.length} image${files.length !== 1 ? "s" : ""}...`);

      const scanOnlyStart = performance.now();
      const scanData = await scanImages(fileIds);
      const totalScanMs = Math.round(performance.now() - scanOnlyStart);

      const resultsWithPreviews = scanData.results.map((result) => ({
        ...result,
        previewUrl: idToPreview[result.file_id] || null,
        batch_scan_ms: totalScanMs,
      }));

      sessionStorage.setItem("scan_results", JSON.stringify(resultsWithPreviews));
      navigate("/results");
    } catch (err) {
      setError(
        err.response?.data?.error ||
        "Unable to reach the scanner service. Check that the backend is running."
      );
    } finally {
      setUploading(false);
      setScanning(false);
      setProgress("");
      setScanStart(null);
    }
  };

  const busy = uploading || scanning;

  return (
    <div className="max-w-3xl mx-auto px-4 py-12 space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-white mb-1">Document Scan</h1>
        <p className="text-slate-400 text-sm">
          Upload images to check for sensitive information before sharing.
        </p>
      </div>

      <DropZone onFilesAdded={handleFilesAdded} disabled={busy} />

      <AnimatePresence>
        {previews.length > 0 && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="grid grid-cols-2 sm:grid-cols-3 gap-3"
          >
            {previews.map((preview, index) => (
              <motion.div
                key={`${preview.name}-${index}`}
                initial={{ opacity: 0, scale: 0.96 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.96 }}
                className="relative group"
              >
                <img
                  src={preview.url}
                  alt={preview.name}
                  className="rounded-lg w-full h-32 object-cover border border-slate-700"
                />
                <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100
                                transition-opacity rounded-lg flex items-center justify-center">
                  <button
                    onClick={() => removeFile(index)}
                    disabled={busy}
                    className="bg-slate-950/80 border border-slate-700 text-slate-100 text-xs px-2 py-1 rounded-md"
                  >
                    Remove
                  </button>
                </div>
                <p className="text-xs text-slate-500 mt-1 truncate">{preview.name}</p>
              </motion.div>
            ))}
          </motion.div>
        )}
      </AnimatePresence>

      {error && (
        <div className="bg-red-950/30 border border-red-900/50 text-red-200
                        rounded-lg p-3 text-sm">
          {error}
        </div>
      )}

      {busy && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="flex items-center gap-3 text-cyan-300 text-sm"
        >
          <svg className="w-4 h-4 animate-spin" viewBox="0 0 24 24" fill="none">
            <circle className="opacity-25" cx="12" cy="12" r="10"
              stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
          </svg>
          <span>
            {progress} <span className="font-mono text-cyan-200">({formatDuration(elapsedMs)})</span>
          </span>
        </motion.div>
      )}

      <div className="flex items-center gap-3">
        <button
          onClick={handleScan}
          disabled={!files.length || busy}
          className="btn-primary"
        >
          {busy ? "Analyzing..." : `Scan ${files.length ? files.length : ""} image${files.length !== 1 ? "s" : ""}`}
        </button>
        {files.length > 0 && !busy && (
          <button
            onClick={() => { setFiles([]); setPreviews([]); setError(null); }}
            className="btn-ghost text-sm"
          >
            Clear all
          </button>
        )}
      </div>

      <p className="text-xs text-slate-600">
        Files are processed for this session and can be reviewed on the results page.
      </p>
    </div>
  );
}
