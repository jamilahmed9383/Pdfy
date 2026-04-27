import { useState } from "react";
import { Layout } from "@/components/layout";
import { FileUploader } from "@/components/ui/file-uploader";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { saveAs } from "file-saver";
import { toast } from "sonner";
import { FileCode2, Loader2, Download, CheckCircle2 } from "lucide-react";
import { getPdfDocument } from "@/lib/pdf-utils";
import { Progress } from "@/components/ui/progress";
import pptxgen from "pptxgenjs";

export default function PdfToPowerpoint() {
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
      const pptx = new pptxgen();

      for (let i = 1; i <= pdf.numPages; i++) {
        const page = await pdf.getPage(i);
        const viewport = page.getViewport({ scale: 2.0 });
        
        // 1. Render page to canvas for background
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

        const dataUrl = canvas.toDataURL("image/jpeg", 0.8);

        // 2. Create slide
        const slide = pptx.addSlide();
        
        // Convert canvas dimensions to inches for PPTX (assuming 96 DPI for canvas roughly)
        const widthInches = viewport.width / 96;
        const heightInches = viewport.height / 96;
        
        // We set slide layout based on first page dimensions if possible, but for simplicity
        // pptxgenjs has predefined layouts. We'll just add the image scaled to fit.
        slide.background = { data: dataUrl };

        // 3. Extract text
        const textContent = await page.getTextContent();
        
        for (const item of textContent.items) {
            if ('str' in item && item.str.trim()) {
                const transform = item.transform;
                // PDF coordinates: origin is bottom-left
                const tx = transform[4];
                const ty = transform[5];
                
                // Map to PPTX coordinates (inches, origin top-left)
                // These are approximations
                const x = (tx * viewport.scale) / 96;
                const y = (viewport.height - ty * viewport.scale) / 96;
                
                // Extremely basic text overlay, making it editable
                slide.addText(item.str, {
                    x: x,
                    y: y,
                    w: 2,
                    h: 0.3,
                    fontSize: 10,
                    color: "000000",
                    bold: false,
                    // adding transparency so it overlays the baked text but remains selectable
                    transparency: 50
                });
            }
        }

        setProgress(Math.round((i / pdf.numPages) * 100));
      }

      const blob = await pptx.write({ outputType: "blob" }) as Blob;
      const url = URL.createObjectURL(blob);
      setResultUrl(url);
      saveAs(blob, `${file.name.replace(".pdf", "")}.pptx`);
      toast.success("PDF converted to PowerPoint successfully!");
    } catch (error: any) {
      console.error(error);
      toast.error(error.message || "Failed to convert PDF to PowerPoint.");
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
          <FileCode2 className="w-12 h-12 text-primary mx-auto mb-4" />
          <h1 className="text-3xl font-bold text-gray-900 mb-2">PDF to PowerPoint</h1>
          <p className="text-gray-600">Turn your PDF files into easy to edit PPTX slideshows.</p>
        </div>

        {!resultUrl ? (
          <Card className="border-0 shadow-lg bg-white overflow-hidden rounded-2xl">
            <CardContent className="p-8">
              {!file ? (
                <FileUploader
                  onFilesSelected={handleFileSelected}
                  multiple={false}
                  title="Select PDF file"
                  description="Drop a PDF file here to convert to PowerPoint"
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
                        "Convert to PPTX"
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
              <p className="text-gray-500 mb-8">Your PowerPoint presentation is ready.</p>
              <div className="flex justify-center gap-4">
                <Button variant="outline" onClick={handleReset}>Convert another</Button>
                <Button asChild size="lg">
                  <a href={resultUrl} download={`${file?.name.replace(".pdf", "")}.pptx`}>
                    <Download className="w-5 h-5 mr-2" />
                    Download PPTX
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
