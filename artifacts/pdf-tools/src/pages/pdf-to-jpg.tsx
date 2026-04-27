import { useState, useRef, useEffect } from "react";
import { Layout } from "@/components/layout";
import { FileUploader } from "@/components/ui/file-uploader";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { saveAs } from "file-saver";
import JSZip from "jszip";
import { toast } from "sonner";
import { Images, Loader2, Download, CheckCircle2 } from "lucide-react";
import { getPdfDocument } from "@/lib/pdf-utils";
import { Progress } from "@/components/ui/progress";

export default function PdfToJpg() {
  const [file, setFile] = useState<File | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [progress, setProgress] = useState(0);
  const [resultUrl, setResultUrl] = useState<string | null>(null);
  const [pageCount, setPageCount] = useState(0);

  const handleFileSelected = async (selectedFiles: File[]) => {
    const f = selectedFiles[0];
    setFile(f);
    setResultUrl(null);
    setProgress(0);
    try {
      const pdf = await getPdfDocument(f);
      setPageCount(pdf.numPages);
    } catch (e) {
      toast.error("Failed to load PDF.");
      setFile(null);
    }
  };

  const handleConvert = async () => {
    if (!file) return;

    try {
      setIsProcessing(true);
      setProgress(0);
      
      const pdf = await getPdfDocument(file);
      const zip = new JSZip();

      for (let i = 1; i <= pdf.numPages; i++) {
        const page = await pdf.getPage(i);
        const viewport = page.getViewport({ scale: 2.0 }); // High DPI
        
        const canvas = document.createElement("canvas");
        const context = canvas.getContext("2d");
        
        if (!context) throw new Error("Could not create canvas context");

        canvas.height = viewport.height;
        canvas.width = viewport.width;

        await page.render({
          canvas,
          canvasContext: context,
          viewport: viewport,
        }).promise;

        const blob = await new Promise<Blob | null>((resolve) => {
          canvas.toBlob((b) => resolve(b), "image/jpeg", 0.92);
        });

        if (blob) {
          zip.file(`page_${i}.jpg`, blob);
        }
        
        setProgress(Math.round((i / pdf.numPages) * 100));
      }

      const zipBlob = await zip.generateAsync({ type: "blob" });
      const url = URL.createObjectURL(zipBlob);
      setResultUrl(url);
      saveAs(zipBlob, `${file.name.replace(".pdf", "")}_images.zip`);
      toast.success("PDF converted to JPGs successfully!");
    } catch (error: any) {
      console.error(error);
      toast.error(error.message || "Failed to convert PDF to JPGs.");
    } finally {
      setIsProcessing(false);
    }
  };

  const handleReset = () => {
    setFile(null);
    setResultUrl(null);
    setProgress(0);
    setPageCount(0);
  };

  return (
    <Layout>
      <div className="max-w-4xl mx-auto px-6 py-12">
        <div className="text-center mb-10">
          <Images className="w-12 h-12 text-primary mx-auto mb-4" />
          <h1 className="text-3xl font-bold text-gray-900 mb-2">PDF to JPG</h1>
          <p className="text-gray-600">Convert each PDF page into a JPG.</p>
        </div>

        {!resultUrl ? (
          <Card className="border-0 shadow-lg bg-white overflow-hidden rounded-2xl">
            <CardContent className="p-8">
              {!file ? (
                <FileUploader
                  onFilesSelected={handleFileSelected}
                  multiple={false}
                  title="Select PDF file"
                  description="Drop a PDF file here to convert to images"
                />
              ) : (
                <div className="space-y-6">
                  <div className="flex items-center justify-between bg-gray-50 p-4 rounded-xl border border-gray-100">
                    <div className="font-medium text-gray-900 truncate max-w-md">{file.name}</div>
                    <div className="text-sm text-gray-500">{pageCount} pages</div>
                  </div>

                  {isProcessing && (
                    <div className="space-y-2">
                      <div className="flex justify-between text-sm text-gray-600">
                        <span>Converting...</span>
                        <span>{progress}%</span>
                      </div>
                      <Progress value={progress} />
                    </div>
                  )}

                  <div className="flex items-center justify-end gap-4 border-t pt-6">
                    <Button variant="ghost" onClick={handleReset} disabled={isProcessing}>Cancel</Button>
                    <Button onClick={handleConvert} disabled={isProcessing} size="lg">
                      {isProcessing ? (
                        <>
                          <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                          Processing...
                        </>
                      ) : (
                        "Convert to JPG"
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
                <CheckCircle2 className="w-10 h-10" />
              </div>
              <h2 className="text-2xl font-bold text-gray-900 mb-2">PDF converted successfully!</h2>
              <p className="text-gray-500 mb-8">Your ZIP file containing the JPG images is ready.</p>
              <div className="flex justify-center gap-4">
                <Button variant="outline" onClick={handleReset}>Convert another</Button>
                <Button asChild size="lg">
                  <a href={resultUrl} download={`${file?.name.replace(".pdf", "")}_images.zip`}>
                    <Download className="w-5 h-5 mr-2" />
                    Download ZIP
                  </a>
                </Button>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </Layout>
  );
}
