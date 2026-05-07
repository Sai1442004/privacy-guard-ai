import React, { useState } from "react";
import { motion } from "framer-motion";
import RiskBadge from "./RiskBadge";
import ConfidenceBar from "./ConfidenceBar";
import { getBlurredImage } from "../utils/api";
import { formatDocumentType, formatDuration } from "../utils/format";

const ENTITY_LABELS = {
  aadhaar: "Aadhaar number",
  pan: "PAN number",
  credit_debit_card: "Payment card",
  passport: "Passport number",
  voter_id: "Voter ID",
  ifsc: "IFSC code",
  account_number: "Account number",
  vehicle_registration: "Vehicle registration",
  dob: "Date of birth",
  phone: "Phone number",
  email: "Email address",
  pincode: "PIN code",
};

export default function ScanResultCard({ result, filePreview }) {
  const [blurURL, setBlurURL] = useState(null);
  const [blurring, setBlurring] = useState(false);
  const [showText, setShowText] = useState(false);

  const handleBlur = async () => {
    setBlurring(true);
    try {
      const blob = await getBlurredImage(result.file_id);
      setBlurURL(URL.createObjectURL(blob));
    } catch (err) {
      alert("Could not create protected copy: " + err.message);
    } finally {
      setBlurring(false);
    }
  };

  const detectionEntries = Object.entries(result.detections || {});

  return (
    <motion.div
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      className="card space-y-5"
    >
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-xs text-slate-500 font-mono mb-1">
            {result.file_id?.slice(0, 12)}
          </p>
          <div className="flex items-center gap-2 flex-wrap">
            <span className="font-semibold text-white">
              {formatDocumentType(result.document_type)}
            </span>
            <span className="text-xs text-slate-500">
              {Math.round((result.doc_confidence || 0) * 100)}% confidence
            </span>
            {result.performance_ms !== undefined && (
              <span className="text-xs text-cyan-300 font-mono">
                {formatDuration(result.performance_ms)}
              </span>
            )}
          </div>
        </div>
        <RiskBadge level={result.risk_level} />
      </div>

      {(filePreview || blurURL) && (
        <div className="grid grid-cols-2 gap-3">
          {filePreview && (
            <div>
              <p className="text-xs text-slate-500 mb-1">Original</p>
              <img src={filePreview} alt="original"
                className="rounded-lg w-full object-cover max-h-40 border border-slate-700" />
            </div>
          )}
          {blurURL && (
            <div>
              <p className="text-xs text-cyan-300 mb-1">Protected copy</p>
              <img src={blurURL} alt="protected"
                className="rounded-lg w-full object-cover max-h-40 border border-cyan-900/60" />
            </div>
          )}
        </div>
      )}

      <ConfidenceBar
        score={result.risk_score || 0}
        level={result.risk_level}
      />

      {result.risk_reasons?.length > 0 && (
        <div className="bg-slate-800/35 rounded-lg p-3 space-y-1">
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
            Assessment
          </p>
          {result.risk_reasons.slice(0, 4).map((reason, index) => (
            <div key={index} className="flex items-start gap-2 text-sm text-slate-300">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-300 mt-2 shrink-0" />
              <span>{cleanReason(reason)}</span>
            </div>
          ))}
        </div>
      )}

      {detectionEntries.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
            Sensitive information
          </p>
          <div className="space-y-2">
            {detectionEntries.map(([entity, matches]) => (
              <div key={entity}
                className="bg-red-950/20 border border-red-900/40 rounded-lg px-3 py-2
                           flex items-center justify-between gap-2 flex-wrap">
                <span className="text-sm text-red-200 font-medium">
                  {ENTITY_LABELS[entity] || entity}
                </span>
                <div className="flex flex-wrap gap-1">
                  {matches.map((match, index) => (
                    <code key={index}
                      className="bg-slate-950/60 text-red-100 text-xs px-2 py-0.5 rounded font-mono">
                      {String(match).length > 20 ? `${String(match).slice(0, 20)}...` : match}
                    </code>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {detectionEntries.length === 0 && (
        <div className="flex items-center gap-2 text-cyan-300 text-sm">
          <span className="w-1.5 h-1.5 rounded-full bg-cyan-300" />
          <span>No sensitive information found in extracted text</span>
        </div>
      )}

      {result.extracted_text && (
        <div>
          <button
            onClick={() => setShowText(!showText)}
            className="text-xs text-slate-500 hover:text-slate-300 transition-colors flex items-center gap-1"
          >
            <span>{showText ? "Hide" : "Show"} extracted text</span>
            <span className="text-slate-600">
              ({Math.round((result.ocr_confidence || 0) * 100)}% confidence)
            </span>
          </button>
          {showText && (
            <motion.pre
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              className="mt-2 bg-slate-950 rounded-lg p-3 text-xs font-mono
                         text-slate-400 whitespace-pre-wrap break-all max-h-40 overflow-y-auto
                         border border-slate-800"
            >
              {result.extracted_text || "(empty)"}
            </motion.pre>
          )}
        </div>
      )}

      <div className="flex gap-2 pt-1">
        {!blurURL && (
          <button
            onClick={handleBlur}
            disabled={blurring}
            className="btn-primary text-sm"
          >
            {blurring ? "Preparing..." : "Create protected copy"}
          </button>
        )}
        {blurURL && (
          <a
            href={blurURL}
            download={`protected_${result.file_id?.slice(0, 8)}.png`}
            className="btn-primary text-sm"
          >
            Download protected copy
          </a>
        )}
      </div>
    </motion.div>
  );
}

function cleanReason(reason) {
  return String(reason)
    .replace("Document classified as", "Identified as")
    .replace("OCR engine:", "Text analysis:")
    .replace("PII", "sensitive information");
}
