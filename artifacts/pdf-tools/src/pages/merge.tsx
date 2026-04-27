import { useState } from "react";
import { Layout } from "@/components/layout";
import { FileUploader } from "@/components/ui/file-uploader";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { PDFDocument } from "pdf-lib";
import { saveAs } from "file-saver";
import { toast } from "sonner";
import { Layers, Loader2, X, GripVertical, Download } from "lucide-react";
import {
  DndContext,
  closestCenter,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
  DragEndEvent,
} from "@dnd-kit/core";
import {
  arrayMove,
  SortableContext,
  sortableKeyboardCoordinates,
  verticalListSortingStrategy,
  useSortable,
} from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";

interface PdfFile {
  id: string;
  file: File;
}

function SortableItem({ item, onRemove }: { item: PdfFile; onRemove: (id: string) => void }) {
  const { attributes, listeners, setNodeRef, transform, transition } = useSortable({ id: item.id });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
  };

  return (
    <div ref={setNodeRef} style={style} className="flex items-center gap-3 bg-white p-3 rounded-lg border border-gray-200 shadow-sm mb-2 group">
      <div {...attributes} {...listeners} className="cursor-grab text-gray-400 hover:text-gray-600 focus:outline-none">
        <GripVertical className="w-5 h-5" />
      </div>
      <div className="flex-grow overflow-hidden text-ellipsis whitespace-nowrap text-sm font-medium">
        {item.file.name}
      </div>
      <button
        onClick={() => onRemove(item.id)}
        className="text-gray-400 hover:text-red-500 transition-colors p-1 rounded-md hover:bg-red-50"
      >
        <X className="w-4 h-4" />
      </button>
    </div>
  );
}

export default function Merge() {
  const [files, setFiles] = useState<PdfFile[]>([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [resultUrl, setResultUrl] = useState<string | null>(null);

  const sensors = useSensors(
    useSensor(PointerSensor),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates,
    })
  );

  const handleFilesSelected = (selectedFiles: File[]) => {
    setFiles((prev) => {
      const newFiles = selectedFiles.filter(
        (f) => !prev.some((pf) => pf.file.name === f.name && pf.file.size === f.size)
      ).map((f) => ({
        id: crypto.randomUUID(),
        file: f,
      }));
      return [...prev, ...newFiles];
    });
    setResultUrl(null);
  };

  const handleRemove = (id: string) => {
    setFiles((prev) => prev.filter((f) => f.id !== id));
  };

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    if (over && active.id !== over.id) {
      setFiles((items) => {
        const oldIndex = items.findIndex((i) => i.id === active.id);
        const newIndex = items.findIndex((i) => i.id === over.id);
        return arrayMove(items, oldIndex, newIndex);
      });
    }
  };

  const handleMerge = async () => {
    if (files.length < 2) {
      toast.error("Please add at least two PDF files to merge.");
      return;
    }

    try {
      setIsProcessing(true);
      const mergedPdf = await PDFDocument.create();

      for (const pdfFile of files) {
        const arrayBuffer = await pdfFile.file.arrayBuffer();
        const pdf = await PDFDocument.load(arrayBuffer);
        const copiedPages = await mergedPdf.copyPages(pdf, pdf.getPageIndices());
        copiedPages.forEach((page) => mergedPdf.addPage(page));
      }

      const mergedPdfFile = await mergedPdf.save();
      const blob = new Blob([mergedPdfFile as BlobPart], { type: "application/pdf" });
      const url = URL.createObjectURL(blob);
      setResultUrl(url);
      saveAs(blob, "merged-document.pdf");
      toast.success("PDFs merged successfully!");
    } catch (error) {
      console.error(error);
      toast.error("Failed to merge PDFs. Please try again.");
    } finally {
      setIsProcessing(false);
    }
  };

  const handleReset = () => {
    setFiles([]);
    setResultUrl(null);
  };

  return (
    <Layout>
      <div className="max-w-4xl mx-auto px-6 py-12">
        <div className="text-center mb-10">
          <Layers className="w-12 h-12 text-primary mx-auto mb-4" />
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Merge PDF files</h1>
          <p className="text-gray-600">Combine PDFs in the order you want with the easiest PDF merger available.</p>
        </div>

        {!resultUrl ? (
          <Card className="border-0 shadow-lg bg-white overflow-hidden rounded-2xl">
            <CardContent className="p-8">
              <FileUploader
                onFilesSelected={handleFilesSelected}
                title="Select PDF files to merge"
                description="Drop multiple PDF files here, or click to select"
              />

              {files.length > 0 && (
                <div className="mt-8">
                  <h3 className="text-sm font-semibold text-gray-700 uppercase tracking-wider mb-4">Selected Files</h3>
                  <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
                    <SortableContext items={files.map(f => f.id)} strategy={verticalListSortingStrategy}>
                      <div className="bg-gray-50 p-4 rounded-xl border border-gray-100 max-h-96 overflow-y-auto">
                        {files.map((item) => (
                          <SortableItem key={item.id} item={item} onRemove={handleRemove} />
                        ))}
                      </div>
                    </SortableContext>
                  </DndContext>
                  
                  <div className="mt-8 flex items-center justify-end gap-4 border-t pt-6">
                    <Button variant="outline" onClick={handleReset}>Clear All</Button>
                    <Button onClick={handleMerge} disabled={files.length < 2 || isProcessing} size="lg">
                      {isProcessing ? (
                        <>
                          <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                          Merging...
                        </>
                      ) : (
                        "Merge PDF"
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
              <h2 className="text-2xl font-bold text-gray-900 mb-2">PDFs merged successfully!</h2>
              <p className="text-gray-500 mb-8">Your merged document is ready.</p>
              <div className="flex justify-center gap-4">
                <Button variant="outline" onClick={handleReset}>Merge more files</Button>
                <Button asChild size="lg">
                  <a href={resultUrl} download="merged-document.pdf">Download Merged PDF</a>
                </Button>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </Layout>
  );
}
