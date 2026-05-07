export function formatDuration(ms) {
  if (!ms || ms < 1000) return `${Math.max(0, Math.round(ms || 0))} ms`;
  return `${(ms / 1000).toFixed(1)} s`;
}

export function formatDocumentType(type) {
  const labels = {
    aadhaar_card: "Identity Document",
    pan_card: "Tax Document",
    bank_passbook: "Financial Document",
    driving_license: "Driving License",
    credit_card: "Payment Card",
    passport: "Passport",
    safe_document: "General Document",
    unknown: "Unclassified Document",
  };

  return labels[type] || "Unclassified Document";
}

export function riskDisplayLabel(level) {
  const labels = {
    CRITICAL: "High Risk",
    HIGH: "High Risk",
    MEDIUM: "Review Needed",
    LOW: "Low Risk",
    UNKNOWN: "Unknown",
  };

  return labels[level] || "Unknown";
}
