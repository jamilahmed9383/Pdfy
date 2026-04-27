import { useState } from "react";
import { Layout } from "@/components/layout";
import { FileUploader } from "@/components/ui/file-uploader";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { PDFDocument } from "pdf-lib";
import { saveAs } from "file-saver";
import { toast } from "sonner";
import { FilePlus2, Loader2, Download } from "lucide-react";

export default function Extract() {
  const [file, setFile] = useState<File | null>(null);
  const [pageCount, setPageCount] = useState<number>(0);
  const [pagesStr, setPagesStr] = useState<string>("1");
  const [isProcessing, setIsProcessing] = useState(false);
  const [resultUrl, setResultUrl] = useState<string | null>(null);

  const handleFileSelected = async (selectedFiles: File[]) => {
    const f = selectedFiles[0];
    setFile(f);
    setResultUrl(null);
    try {
      const arrayBuffer = await f.arrayBuffer();
      const pdf = await PDFDocument.load(arrayBuffer);
      setPageCount(pdf.getPageCount());
    } catch (e) {
      toast.error("Failed to load PDF to count pages.");
      setFile(null);
    }
  };

  const parsePages = (str: string, maxPages: number): number[] => {
    const parts = str.split(",").map((s) => s.trim());
    const pages = new Set<number>();
    for (const part of parts) {
      if (!part) continue;
      if (part.includes("-")) {
        const [startStr, endStr] = part.split("-");
        const start = parseInt(startStr, 10);
        const end = parseInt(endStr, 10);
        if (isNaN(start) || isNaN(end) || start < 1 || end > maxPages || start > end) {
          throw new Error(`Invalid range: ${part}`);
        }
        for (let i = start; i <= end; i++) pages.add(i);
      } else {
        const page = parseInt(part, 10);
        if (isNaN(page) || page < 1 || page > maxPages) {
          throw new Error(`Invalid page: ${part}`);
        }
        pages.add(page);
      }
    }
    return Array.from(pages).sort((a, b) => a - b);
  };

  const handleExtract = async () => {
    if (!file) return;

    try {
      setIsProcessing(true);
      const pagesToExtract = parsePages(pagesStr, pageCount);
      if (pagesToExtract.length === 0) throw new Error("No valid pages provided.");

      const arrayBuffer = await file.arrayBuffer();
      const sourcePdf = await PDFDocument.load(arrayBuffer);
      
      const newPdf = await PDFDocument.create();
      const zeroBasedIndices = pagesToExtract.map(p => p - 1);
      const copiedPages = await newPdf.copyPages(sourcePdf, zeroBasedIndices);
      copiedPages.forEach(page => newPdf.addPage(page));
      
      const pdfBytes = await newPdf.save();
      const blob = new Blob([pdfBytes as BlobPart], { type: "application/pdf" });
      const url = URL.createObjectURL(blob);
      setResultUrl(url);
      saveAs(blob, `${file.name.replace(".pdf", "")}_extracted.pdf`);
      toast.success("Pages extracted successfully!");
    } catch (error: any) {
      console.error(error);
      toast.error(error.message || "Failed to extract pages. Please check your selection.");
    } finally {
      setIsProcessing(false);
    }
  };

  const handleReset = () => {
    setFile(null);
    setPageCount(0);
    setResultUrl(null);
  };

  return (
    <Layout>
      <div className="max-w-4xl mx-auto px-6 py-12">
        <div className="text-center mb-10">
          <FilePlus2 className="w-12 h-12 text-primary mx-auto mb-4" />
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Extract pages</h1>
          <p className="text-gray-600">Get a new document containing only the desired pages.</p>
        </div>

        {!resultUrl ? (
          <Card className="border-0 shadow-lg bg-white overflow-hidden rounded-2xl">
            <CardContent className="p-8">
              {!file ? (
                <FileUploader
                  onFilesSelected={handleFileSelected}
                  multiple={false}
                  title="Select PDF file"
                  description="Drop a PDF file here to extract pages from"
                />
              ) : (
                <div className="space-y-6">
                  <div className="flex items-center justify-between bg-gray-50 p-4 rounded-xl border border-gray-100">
                    <div className="font-medium text-gray-900 truncate max-w-md">{file.name}</div>
                    <div className="text-sm text-gray-500">{pageCount} pages</div>
                  </div>

                  <div className="space-y-3">
                    <label className="block text-sm font-medium text-gray-700">
                      Pages to extract (e.g. 1, 3, 5-7)
                    </label>
                    <Input
                      value={pagesStr}
                      onChange={(e) => setPagesStr(e.target.value)}
                      placeholder="1, 3, 5-7"
                      className="font-mono"
                    />
                    <p className="text-xs text-gray-500">These pages will be combined into a single new PDF file.</p>
                  </div>

                  <div className="flex items-center justify-end gap-4 border-t pt-6">
                    <Button variant="ghost" onClick={handleReset}>Cancel</Button>
                    <Button onClick={handleExtract} disabled={!pagesStr.trim() || isProcessing} size="lg">
                      {isProcessing ? (
                        <>
                          <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                          Extracting...
                        </>
                      ) : (
                        "Extract Pages"
                      )}
                    </Button>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        ) : (
          <Card className="border-0 shadow-lg bg-white overflow-hidden rounded-2xl text-center py-16">
            <CardContent>
              <div className="w-20 h-20 bg-green-100 text-green-500 rounded-full flex items-center justify-center mx-auto mb-6">
                <Download className="w-10 h-10" />
              </div>
              <h2 className="text-2xl font-bold text-gray-900 mb-2">Pages extracted successfully!</h2>
              <p className="text-gray-500 mb-8">Your new PDF document is ready.</p>
              <div className="flex justify-center gap-4">
                <Button variant="outline" onClick={handleReset}>Extract more</Button>
                <Button asChild size="lg">
                  <a href={resultUrl} download={`${file?.name.replace(".pdf", "")}_extracted.pdf`}>Download PDF</a>
                </Button>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </Layout>
  );
}
