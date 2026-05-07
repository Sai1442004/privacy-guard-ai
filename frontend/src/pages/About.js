import React from "react";
import { motion } from "framer-motion";

const sections = [
  {
    title: "Processing Pipeline",
    body: "Uploads pass through document classification, risk estimation, text extraction when needed, entity detection, and redaction metadata generation.",
  },
  {
    title: "Text Analysis",
    body: "The scanner uses a fast text pass first and falls back to heavier recognition only when confidence is low. This keeps routine scans responsive while preserving coverage for noisy images.",
  },
  {
    title: "Detection Rules",
    body: "Structured identifiers such as Aadhaar, PAN, IFSC, payment cards, phone numbers, and email addresses are validated with format checks to reduce false positives.",
  },
  {
    title: "Risk Scoring",
    body: "Each result combines document type, detected entities, confidence, and context into a 0-100 score. Items with stronger identity or financial signals are prioritized for review.",
  },
  {
    title: "Protected Output",
    body: "When requested, matched regions are masked on a copy of the original image so the file can be shared with less exposure.",
  },
];

const stack = [
  "Flask",
  "OpenCV",
  "NumPy",
  "pytesseract",
  "EasyOCR",
  "ONNX Runtime",
  "React",
  "Tailwind CSS",
];

export default function About() {
  return (
    <div className="max-w-3xl mx-auto px-4 py-12 space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-white mb-1">Architecture</h1>
        <p className="text-slate-400 text-sm">
          A compact image review pipeline for privacy risk assessment.
        </p>
      </div>

      <div className="space-y-4">
        {sections.map((section, index) => (
          <motion.div
            key={section.title}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.04 }}
            className="card"
          >
            <div className="flex items-start gap-3">
              <span className="text-xs text-cyan-300 font-mono mt-1">
                {String(index + 1).padStart(2, "0")}
              </span>
              <div>
                <h2 className="font-semibold text-white mb-1">{section.title}</h2>
                <p className="text-slate-400 text-sm leading-relaxed">{section.body}</p>
              </div>
            </div>
          </motion.div>
        ))}
      </div>

      <div className="card">
        <h2 className="font-semibold text-white mb-3">Implementation</h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-sm">
          {stack.map((item) => (
            <span key={item}
              className="bg-slate-800/70 text-slate-300 px-2 py-1 rounded font-mono text-xs">
              {item}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
