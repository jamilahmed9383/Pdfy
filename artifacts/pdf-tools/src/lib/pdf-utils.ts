import { GlobalWorkerOptions, getDocument } from "pdfjs-dist";
import workerSrc from "pdfjs-dist/build/pdf.worker.min.mjs?url";

let initialized = false;

export function initPdfWorker() {
  if (!initialized) {
    GlobalWorkerOptions.workerSrc = workerSrc;
    initialized = true;
  }
}

export async function getPdfDocument(file: File) {
  initPdfWorker();
  const arrayBuffer = await file.arrayBuffer();
  const loadingTask = getDocument({ data: arrayBuffer });
  return await loadingTask.promise;
}
