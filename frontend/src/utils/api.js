/**
 * API Utility
 * ===========
 * Centralised Axios wrapper for all backend calls.
 * Base URL points to the Flask backend running on localhost:5000.
 */

import axios from "axios";

const api = axios.create({
  baseURL: "http://127.0.0.1:5000/api",
  timeout: 60000,  // 60 s – OCR can be slow on large images
});

/**
 * Upload one or more image files to the backend.
 * @param {File[]} files
 * @returns {Promise<{ uploaded: Array<{id, original_name, path}>, count: number }>}
 */
export async function uploadImages(files) {
  const formData = new FormData();
  files.forEach((file) => formData.append("files", file));
  const { data } = await api.post("/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

/**
 * Run the full privacy-detection pipeline on uploaded file IDs.
 * @param {string[]} fileIds
 * @returns {Promise<{ results: ScanResult[] }>}
 */
export async function scanImages(fileIds) {
  const { data } = await api.post("/scan", { file_ids: fileIds });
  return data;
}

/**
 * Fetch cached scan result for a specific file.
 * @param {string} fileId
 * @returns {Promise<ScanResult>}
 */
export async function getResult(fileId) {
  const { data } = await api.get(`/results/${fileId}`);
  return data;
}

/**
 * Request a blurred version of the image.
 * @param {string} fileId
 * @returns {Promise<Blob>}  PNG image blob
 */
export async function getBlurredImage(fileId) {
  const { data } = await api.post("/blur", { file_id: fileId },
    { responseType: "blob" });
  return data;
}

export default api;
