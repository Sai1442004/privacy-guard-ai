import React from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";

const capabilities = [
  {
    title: "Document Review",
    desc: "Checks images for identity, financial, and contact data.",
  },
  {
    title: "Risk Prioritization",
    desc: "Ranks findings so sensitive files are easy to review first.",
  },
  {
    title: "Redaction Output",
    desc: "Creates a protected copy with detected regions masked.",
  },
];

const documentTypes = [
  "Identity documents",
  "Tax documents",
  "Bank records",
  "Driving licenses",
  "Payment cards",
  "Passports",
  "Voter IDs",
  "Personal files",
];

export default function Home() {
  return (
    <div className="max-w-5xl mx-auto px-4 py-16 space-y-16">
      <motion.div
        initial={{ opacity: 0, y: 18 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45 }}
        className="text-center space-y-6"
      >
        <div className="inline-flex items-center gap-2 bg-cyan-500/10 border border-cyan-500/20
                        text-cyan-300 text-xs font-medium px-3 py-1.5 rounded-full">
          <span className="w-1.5 h-1.5 bg-cyan-300 rounded-full" />
          Secure document review
        </div>

        <h1 className="text-4xl md:text-6xl font-semibold tracking-tight text-white">
          Privacy Risk Scanner
        </h1>
        <p className="text-slate-400 text-lg max-w-2xl mx-auto leading-relaxed">
          Review images for sensitive personal information, assess risk, and
          generate a redacted copy for safer sharing.
        </p>

        <div className="flex justify-center gap-3 flex-wrap">
          <Link to="/scan" className="btn-primary text-base px-6 py-3">
            Start scan
          </Link>
          <Link to="/about" className="btn-ghost text-base px-6 py-3">
            View architecture
          </Link>
        </div>
      </motion.div>

      <div>
        <h2 className="text-center text-xl font-semibold text-white mb-6">
          Core workflow
        </h2>
        <div className="grid sm:grid-cols-3 gap-4">
          {capabilities.map((item, index) => (
            <motion.div
              key={item.title}
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.05 }}
              className="card hover:border-slate-700 transition-colors"
            >
              <div className="text-xs text-cyan-300 font-mono mb-3">
                0{index + 1}
              </div>
              <h3 className="font-semibold text-white mb-2">{item.title}</h3>
              <p className="text-slate-400 text-sm leading-relaxed">{item.desc}</p>
            </motion.div>
          ))}
        </div>
      </div>

      <div className="card">
        <h2 className="font-semibold text-white mb-4">Supported content</h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {documentTypes.map((label) => (
            <div key={label} className="bg-slate-800/40 border border-slate-800 rounded-lg p-3">
              <div className="text-sm text-slate-300">{label}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
