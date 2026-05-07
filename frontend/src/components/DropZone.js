import React, { useCallback } from "react";
import { useDropzone } from "react-dropzone";

const ACCEPT = { "image/*": [".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"] };

export default function DropZone({ onFilesAdded, disabled }) {
  const onDrop = useCallback(
    (accepted) => {
      if (accepted.length) onFilesAdded(accepted);
    },
    [onFilesAdded]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPT,
    multiple: true,
    disabled,
  });

  return (
    <div
      {...getRootProps()}
      className={`
        relative border border-dashed rounded-xl p-10 text-center cursor-pointer
        transition-colors duration-200 select-none
        ${isDragActive
          ? "border-cyan-400 bg-cyan-950/20"
          : "border-slate-700 hover:border-slate-500 bg-slate-900/30"
        }
        ${disabled ? "opacity-40 cursor-not-allowed" : ""}
      `}
    >
      <input {...getInputProps()} />

      <div className="flex flex-col items-center gap-4">
        <div className={`w-12 h-12 rounded-xl flex items-center justify-center border
          ${isDragActive ? "bg-cyan-500/10 border-cyan-500/20" : "bg-slate-900 border-slate-800"}`}>
          <svg className={`w-6 h-6 ${isDragActive ? "text-cyan-300" : "text-slate-500"}`}
            fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
              d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
          </svg>
        </div>

        {isDragActive ? (
          <p className="text-cyan-300 font-medium">Drop files to upload</p>
        ) : (
          <>
            <p className="text-slate-300 font-medium">
              Drag images here
            </p>
            <p className="text-slate-500 text-sm">
              or browse files - PNG, JPG, BMP, TIFF, WEBP
            </p>
          </>
        )}
      </div>
    </div>
  );
}
