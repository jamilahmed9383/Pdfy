import { useState, useRef, useEffect, useCallback, MouseEvent as ReactMouseEvent } from "react";
import { Layout } from "@/components/layout";
import { FileUploader } from "@/components/ui/file-uploader";
import { Button } from "@/components/ui/button";
import { PDFDocument, rgb, StandardFonts } from "pdf-lib";
import { saveAs } from "file-saver";
import { toast } from "sonner";
import {
  PenTool,
  Loader2,
  Save,
  RotateCw,
  Trash2,
  ArrowUp,
  ArrowDown,
  MousePointer2,
  Type as TypeIcon,
  Pencil,
  Square,
  Image as ImageIcon,
  Minus,
  Undo2,
} from "lucide-react";
import { getPdfDocument } from "@/lib/pdf-utils";

type Tool = "select" | "text" | "draw" | "rect" | "line" | "image";

interface Point {
  x: number;
  y: number;
}

type Annotation =
  | { id: string; type: "text"; x: number; y: number; text: string; size: number; color: string }
  | { id: string; type: "rect"; x: number; y: number; w: number; h: number; color: string }
  | { id: string; type: "line"; x1: number; y1: number; x2: number; y2: number; color: string; width: number }
  | { id: string; type: "draw"; points: Point[]; color: string; width: number }
  | { id: string; type: "image"; x: number; y: number; w: number; h: number; src: string; mime: string };

interface PageData {
  id: string;
  index: number;
  thumbnailDataUrl: string | null;
  rotation: number;
  deleted: boolean;
  width: number;
  height: number;
  annotations: Annotation[];
}

const COLOR_SWATCHES = ["#ef4444", "#f97316", "#eab308", "#22c55e", "#3b82f6", "#8b5cf6", "#000000", "#ffffff"];

function hexToRgbObj(hex: string): { r: number; g: number; b: number } {
  const clean = hex.replace("#", "");
  const r = parseInt(clean.substring(0, 2), 16) / 255;
  const g = parseInt(clean.substring(2, 4), 16) / 255;
  const b = parseInt(clean.substring(4, 6), 16) / 255;
  return { r, g, b };
}

export default function Edit() {
  const [file, setFile] = useState<File | null>(null);
  const [pages, setPages] = useState<PageData[]>([]);
  const [currentPageId, setCurrentPageId] = useState<string | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isLoadingPreview, setIsLoadingPreview] = useState(false);

  const [tool, setTool] = useState<Tool>("select");
  const [color, setColor] = useState<string>("#ef4444");
  const [textSize, setTextSize] = useState<number>(16);
  const [strokeWidth, setStrokeWidth] = useState<number>(3);

  const [renderScale, setRenderScale] = useState<number>(1);
  const [pageRenderUrl, setPageRenderUrl] = useState<string | null>(null);
  const [renderedSize, setRenderedSize] = useState<{ w: number; h: number }>({ w: 0, h: 0 });

  const stageRef = useRef<HTMLDivElement | null>(null);
  const pdfDocRef = useRef<Awaited<ReturnType<typeof getPdfDocument>> | null>(null);
  const drawingRef = useRef<{ active: boolean; start?: Point; tempId?: string }>({ active: false });
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const currentPage = pages.find((p) => p.id === currentPageId) ?? null;

  const updateAnnotations = useCallback(
    (pageId: string, updater: (annos: Annotation[]) => Annotation[]) => {
      setPages((prev) => prev.map((p) => (p.id === pageId ? { ...p, annotations: updater(p.annotations) } : p)));
    },
    [],
  );

  const handleFileSelected = async (selectedFiles: File[]) => {
    const f = selectedFiles[0];
    if (!f) return;
    setFile(f);
    setIsLoadingPreview(true);
    try {
      const pdf = await getPdfDocument(f);
      pdfDocRef.current = pdf;
      const newPages: PageData[] = [];
      for (let i = 1; i <= pdf.numPages; i++) {
        const page = await pdf.getPage(i);
        const fullViewport = page.getViewport({ scale: 1 });
        const thumbViewport = page.getViewport({ scale: 0.4 });
        const canvas = document.createElement("canvas");
        const context = canvas.getContext("2d");
        if (context) {
          canvas.width = thumbViewport.width;
          canvas.height = thumbViewport.height;
          await page.render({ canvas, canvasContext: context, viewport: thumbViewport }).promise;
          newPages.push({
            id: crypto.randomUUID(),
            index: i - 1,
            thumbnailDataUrl: canvas.toDataURL("image/jpeg", 0.7),
            rotation: 0,
            deleted: false,
            width: fullViewport.width,
            height: fullViewport.height,
            annotations: [],
          });
        }
      }
      setPages(newPages);
      setCurrentPageId(newPages[0]?.id ?? null);
    } catch (e) {
      console.error(e);
      toast.error("Failed to load PDF preview.");
      setFile(null);
    } finally {
      setIsLoadingPreview(false);
    }
  };

  // Render the current page at fitted size when it changes
  useEffect(() => {
    if (!currentPage || !pdfDocRef.current) {
      setPageRenderUrl(null);
      return;
    }
    let cancelled = false;
    (async () => {
      const pdf = pdfDocRef.current!;
      const page = await pdf.getPage(currentPage.index + 1);
      const stage = stageRef.current;
      const maxW = (stage?.clientWidth ?? 800) - 32;
      const maxH = (stage?.clientHeight ?? 700) - 32;
      const baseViewport = page.getViewport({ scale: 1 });
      const scale = Math.min(maxW / baseViewport.width, maxH / baseViewport.height, 2);
      const viewport = page.getViewport({ scale });
      const canvas = document.createElement("canvas");
      const ctx = canvas.getContext("2d");
      if (!ctx) return;
      canvas.width = viewport.width;
      canvas.height = viewport.height;
      await page.render({ canvas, canvasContext: ctx, viewport }).promise;
      if (cancelled) return;
      setRenderScale(scale);
      setRenderedSize({ w: viewport.width, h: viewport.height });
      setPageRenderUrl(canvas.toDataURL("image/png"));
    })();
    return () => {
      cancelled = true;
    };
  }, [currentPageId, pages.length]);

  const localPoint = (e: ReactMouseEvent): Point => {
    const stage = stageRef.current;
    if (!stage) return { x: 0, y: 0 };
    const rect = stage.getBoundingClientRect();
    return { x: e.clientX - rect.left, y: e.clientY - rect.top };
  };

  const handleStageMouseDown = (e: ReactMouseEvent) => {
    if (!currentPage) return;
    const p = localPoint(e);

    if (tool === "text") {
      const text = window.prompt("Enter text");
      if (!text) return;
      const id = crypto.randomUUID();
      updateAnnotations(currentPage.id, (a) => [
        ...a,
        { id, type: "text", x: p.x, y: p.y, text, size: textSize, color },
      ]);
    } else if (tool === "rect") {
      const id = crypto.randomUUID();
      drawingRef.current = { active: true, start: p, tempId: id };
      updateAnnotations(currentPage.id, (a) => [
        ...a,
        { id, type: "rect", x: p.x, y: p.y, w: 0, h: 0, color },
      ]);
    } else if (tool === "line") {
      const id = crypto.randomUUID();
      drawingRef.current = { active: true, start: p, tempId: id };
      updateAnnotations(currentPage.id, (a) => [
        ...a,
        { id, type: "line", x1: p.x, y1: p.y, x2: p.x, y2: p.y, color, width: strokeWidth },
      ]);
    } else if (tool === "draw") {
      const id = crypto.randomUUID();
      drawingRef.current = { active: true, start: p, tempId: id };
      updateAnnotations(currentPage.id, (a) => [
        ...a,
        { id, type: "draw", points: [p], color, width: strokeWidth },
      ]);
    } else if (tool === "image") {
      fileInputRef.current?.click();
    }
  };

  const handleStageMouseMove = (e: ReactMouseEvent) => {
    if (!drawingRef.current.active || !currentPage) return;
    const p = localPoint(e);
    const tempId = drawingRef.current.tempId!;
    updateAnnotations(currentPage.id, (annos) =>
      annos.map((a) => {
        if (a.id !== tempId) return a;
        if (a.type === "rect") {
          const start = drawingRef.current.start!;
          const x = Math.min(start.x, p.x);
          const y = Math.min(start.y, p.y);
          const w = Math.abs(p.x - start.x);
          const h = Math.abs(p.y - start.y);
          return { ...a, x, y, w, h };
        }
        if (a.type === "line") {
          return { ...a, x2: p.x, y2: p.y };
        }
        if (a.type === "draw") {
          return { ...a, points: [...a.points, p] };
        }
        return a;
      }),
    );
  };

  const handleStageMouseUp = () => {
    drawingRef.current = { active: false };
  };

  const handleImageInput = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f || !currentPage) return;
    const mime = f.type === "image/jpeg" || f.type === "image/jpg" ? "image/jpeg" : "image/png";
    const reader = new FileReader();
    reader.onload = () => {
      const src = String(reader.result);
      const img = new window.Image();
      img.onload = () => {
        const maxDim = 200;
        const ratio = img.width / img.height;
        const w = ratio > 1 ? maxDim : maxDim * ratio;
        const h = ratio > 1 ? maxDim / ratio : maxDim;
        const id = crypto.randomUUID();
        updateAnnotations(currentPage.id, (a) => [
          ...a,
          { id, type: "image", x: 40, y: 40, w, h, src, mime },
        ]);
      };
      img.src = src;
    };
    reader.readAsDataURL(f);
    e.target.value = "";
  };

  const handleUndo = () => {
    if (!currentPage) return;
    updateAnnotations(currentPage.id, (a) => a.slice(0, -1));
  };

  const handleRotate = (id: string) => {
    setPages((prev) => prev.map((p) => (p.id === id ? { ...p, rotation: (p.rotation + 90) % 360 } : p)));
  };

  const handleDelete = (id: string) => {
    setPages((prev) => prev.map((p) => (p.id === id ? { ...p, deleted: true } : p)));
    if (id === currentPageId) {
      const next = pages.find((p) => !p.deleted && p.id !== id);
      setCurrentPageId(next?.id ?? null);
    }
  };

  const handleRestore = (id: string) => {
    setPages((prev) => prev.map((p) => (p.id === id ? { ...p, deleted: false } : p)));
  };

  const movePage = (id: string, direction: "up" | "down") => {
    const idx = pages.findIndex((p) => p.id === id);
    if (idx < 0) return;
    if ((direction === "up" && idx === 0) || (direction === "down" && idx === pages.length - 1)) return;
    const newPages = [...pages];
    const swapIndex = direction === "up" ? idx - 1 : idx + 1;
    [newPages[idx], newPages[swapIndex]] = [newPages[swapIndex]!, newPages[idx]!];
    setPages(newPages);
  };

  const handleSave = async () => {
    if (!file) return;
    try {
      setIsProcessing(true);
      const arrayBuffer = await file.arrayBuffer();
      const sourcePdf = await PDFDocument.load(arrayBuffer);
      const newPdf = await PDFDocument.create();
      const helvetica = await newPdf.embedFont(StandardFonts.Helvetica);

      const activePages = pages.filter((p) => !p.deleted);
      for (const pageData of activePages) {
        const [copiedPage] = await newPdf.copyPages(sourcePdf, [pageData.index]);
        if (!copiedPage) continue;
        if (pageData.rotation !== 0) {
          const currentRot = copiedPage.getRotation().angle;
          copiedPage.setRotation({ type: "degrees", angle: currentRot + pageData.rotation } as any);
        }
        const added = newPdf.addPage(copiedPage);

        // Apply annotations using PDF coordinate system (origin bottom-left, y up).
        // Pixel coords in editor were captured at renderScale relative to a viewport
        // sized to pageData.width × pageData.height (PDF units, page rotation = 0).
        const pageH = pageData.height;
        const toPdfX = (px: number) => px / renderScale;
        const toPdfY = (py: number) => pageH - py / renderScale;

        for (const a of pageData.annotations) {
          if (a.type === "text") {
            const c = hexToRgbObj(a.color);
            added.drawText(a.text, {
              x: toPdfX(a.x),
              y: toPdfY(a.y) - a.size,
              size: a.size,
              font: helvetica,
              color: rgb(c.r, c.g, c.b),
            });
          } else if (a.type === "rect") {
            const c = hexToRgbObj(a.color);
            added.drawRectangle({
              x: toPdfX(a.x),
              y: toPdfY(a.y + a.h),
              width: a.w / renderScale,
              height: a.h / renderScale,
              borderColor: rgb(c.r, c.g, c.b),
              borderWidth: 1.5,
              color: rgb(c.r, c.g, c.b),
              opacity: 0.3,
            });
          } else if (a.type === "line") {
            const c = hexToRgbObj(a.color);
            added.drawLine({
              start: { x: toPdfX(a.x1), y: toPdfY(a.y1) },
              end: { x: toPdfX(a.x2), y: toPdfY(a.y2) },
              thickness: a.width,
              color: rgb(c.r, c.g, c.b),
            });
          } else if (a.type === "draw") {
            const c = hexToRgbObj(a.color);
            for (let i = 1; i < a.points.length; i++) {
              const prev = a.points[i - 1]!;
              const cur = a.points[i]!;
              added.drawLine({
                start: { x: toPdfX(prev.x), y: toPdfY(prev.y) },
                end: { x: toPdfX(cur.x), y: toPdfY(cur.y) },
                thickness: a.width,
                color: rgb(c.r, c.g, c.b),
              });
            }
          } else if (a.type === "image") {
            const bytes = Uint8Array.from(atob(a.src.split(",")[1] ?? ""), (ch) => ch.charCodeAt(0));
            const embedded =
              a.mime === "image/jpeg" ? await newPdf.embedJpg(bytes) : await newPdf.embedPng(bytes);
            added.drawImage(embedded, {
              x: toPdfX(a.x),
              y: toPdfY(a.y + a.h),
              width: a.w / renderScale,
              height: a.h / renderScale,
            });
          }
        }
      }

      const pdfBytes = await newPdf.save();
      const blob = new Blob([pdfBytes as any], { type: "application/pdf" });
      saveAs(blob, `${file.name.replace(/\.pdf$/i, "")}_edited.pdf`);
      toast.success("Edited PDF saved.");
    } catch (error) {
      console.error(error);
      toast.error("Failed to save edited PDF.");
    } finally {
      setIsProcessing(false);
    }
  };

  const handleReset = () => {
    setFile(null);
    setPages([]);
    setCurrentPageId(null);
    pdfDocRef.current = null;
    setPageRenderUrl(null);
  };

  return (
    <Layout>
      {!file ? (
        <div className="max-w-2xl mx-auto px-6 py-16">
          <div className="text-center mb-10">
            <PenTool className="w-12 h-12 text-primary mx-auto mb-4" />
            <h1 className="text-3xl font-bold text-gray-900 mb-2">Edit PDF</h1>
            <p className="text-gray-600">
              Add text, draw, highlight, place images, and reorganize pages — all in your browser.
            </p>
          </div>
          <FileUploader
            onFilesSelected={handleFileSelected}
            multiple={false}
            title="Select PDF file"
            description="Drop a PDF file here to edit"
          />
        </div>
      ) : (
        <div className="h-[calc(100dvh-64px)] flex flex-col bg-gray-100">
          {/* Toolbar */}
          <div className="bg-white border-b px-4 py-2 flex items-center justify-between gap-4 flex-wrap">
            <div className="flex items-center gap-1">
              <ToolButton active={tool === "select"} onClick={() => setTool("select")} icon={<MousePointer2 className="w-4 h-4" />} label="Select" />
              <ToolButton active={tool === "text"} onClick={() => setTool("text")} icon={<TypeIcon className="w-4 h-4" />} label="Text" />
              <ToolButton active={tool === "draw"} onClick={() => setTool("draw")} icon={<Pencil className="w-4 h-4" />} label="Draw" />
              <ToolButton active={tool === "rect"} onClick={() => setTool("rect")} icon={<Square className="w-4 h-4" />} label="Highlight" />
              <ToolButton active={tool === "line"} onClick={() => setTool("line")} icon={<Minus className="w-4 h-4" />} label="Line" />
              <ToolButton active={tool === "image"} onClick={() => setTool("image")} icon={<ImageIcon className="w-4 h-4" />} label="Image" />
              <input
                ref={fileInputRef}
                type="file"
                accept="image/png,image/jpeg"
                className="hidden"
                onChange={handleImageInput}
              />
              <div className="mx-3 h-6 w-px bg-gray-200" />
              <div className="flex items-center gap-1">
                {COLOR_SWATCHES.map((c) => (
                  <button
                    key={c}
                    onClick={() => setColor(c)}
                    className={`w-5 h-5 rounded-full border ${color === c ? "ring-2 ring-offset-1 ring-primary" : "border-gray-300"}`}
                    style={{ backgroundColor: c }}
                    title={c}
                  />
                ))}
              </div>
              {tool === "text" && (
                <div className="ml-3 flex items-center gap-2 text-sm text-gray-600">
                  Size
                  <input
                    type="number"
                    min={8}
                    max={96}
                    value={textSize}
                    onChange={(e) => setTextSize(Number(e.target.value))}
                    className="w-16 px-2 py-1 border rounded text-sm"
                  />
                </div>
              )}
              {(tool === "draw" || tool === "line") && (
                <div className="ml-3 flex items-center gap-2 text-sm text-gray-600">
                  Width
                  <input
                    type="number"
                    min={1}
                    max={20}
                    value={strokeWidth}
                    onChange={(e) => setStrokeWidth(Number(e.target.value))}
                    className="w-16 px-2 py-1 border rounded text-sm"
                  />
                </div>
              )}
              <div className="mx-3 h-6 w-px bg-gray-200" />
              <Button variant="outline" size="sm" onClick={handleUndo} disabled={!currentPage || currentPage.annotations.length === 0}>
                <Undo2 className="w-4 h-4 mr-1" /> Undo
              </Button>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-600 truncate max-w-xs">{file.name}</span>
              <Button variant="outline" size="sm" onClick={handleReset}>Cancel</Button>
              <Button size="sm" onClick={handleSave} disabled={isProcessing || pages.every((p) => p.deleted)}>
                {isProcessing ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Save className="w-4 h-4 mr-2" />}
                Save PDF
              </Button>
            </div>
          </div>

          <div className="flex-1 flex overflow-hidden">
            {/* Sidebar */}
            <aside className="w-56 border-r bg-white overflow-y-auto p-3 space-y-3">
              {isLoadingPreview ? (
                <div className="text-center text-sm text-gray-500 py-8">
                  <Loader2 className="w-5 h-5 animate-spin mx-auto mb-2" /> Loading...
                </div>
              ) : (
                pages.map((p, i) => (
                  <div
                    key={p.id}
                    onClick={() => !p.deleted && setCurrentPageId(p.id)}
                    className={`relative rounded border p-2 cursor-pointer transition ${
                      p.deleted ? "opacity-40" : currentPageId === p.id ? "border-primary ring-2 ring-primary/30" : "border-gray-200 hover:border-gray-300"
                    }`}
                  >
                    <div className="text-[10px] text-gray-500 mb-1">Page {i + 1}</div>
                    {p.thumbnailDataUrl && (
                      <img
                        src={p.thumbnailDataUrl}
                        alt={`Page ${i + 1}`}
                        className="w-full h-auto"
                        style={{ transform: `rotate(${p.rotation}deg)` }}
                      />
                    )}
                    <div className="mt-2 grid grid-cols-4 gap-1">
                      <button onClick={(e) => { e.stopPropagation(); handleRotate(p.id); }} className="p-1 rounded hover:bg-gray-100 text-gray-600" title="Rotate">
                        <RotateCw className="w-3.5 h-3.5" />
                      </button>
                      <button onClick={(e) => { e.stopPropagation(); movePage(p.id, "up"); }} disabled={i === 0} className="p-1 rounded hover:bg-gray-100 text-gray-600 disabled:opacity-30" title="Up">
                        <ArrowUp className="w-3.5 h-3.5" />
                      </button>
                      <button onClick={(e) => { e.stopPropagation(); movePage(p.id, "down"); }} disabled={i === pages.length - 1} className="p-1 rounded hover:bg-gray-100 text-gray-600 disabled:opacity-30" title="Down">
                        <ArrowDown className="w-3.5 h-3.5" />
                      </button>
                      {p.deleted ? (
                        <button onClick={(e) => { e.stopPropagation(); handleRestore(p.id); }} className="p-1 rounded hover:bg-green-50 text-green-600" title="Restore">
                          <RotateCw className="w-3.5 h-3.5" />
                        </button>
                      ) : (
                        <button onClick={(e) => { e.stopPropagation(); handleDelete(p.id); }} className="p-1 rounded hover:bg-red-50 text-red-600" title="Delete">
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  </div>
                ))
              )}
            </aside>

            {/* Stage */}
            <div ref={stageRef} className="flex-1 overflow-auto flex items-start justify-center p-4 bg-gray-100">
              {currentPage && pageRenderUrl ? (
                <div
                  className="relative shadow-lg bg-white"
                  style={{ width: renderedSize.w, height: renderedSize.h }}
                  onMouseDown={handleStageMouseDown}
                  onMouseMove={handleStageMouseMove}
                  onMouseUp={handleStageMouseUp}
                  onMouseLeave={handleStageMouseUp}
                >
                  <img
                    src={pageRenderUrl}
                    alt="Current page"
                    className="block select-none pointer-events-none"
                    style={{ width: renderedSize.w, height: renderedSize.h }}
                  />
                  <svg
                    className="absolute inset-0 pointer-events-none"
                    width={renderedSize.w}
                    height={renderedSize.h}
                  >
                    {currentPage.annotations.map((a) => {
                      if (a.type === "text") {
                        return (
                          <text key={a.id} x={a.x} y={a.y} fontSize={a.size} fill={a.color} fontFamily="Helvetica, Arial, sans-serif">
                            {a.text}
                          </text>
                        );
                      }
                      if (a.type === "rect") {
                        return (
                          <rect key={a.id} x={a.x} y={a.y} width={a.w} height={a.h} stroke={a.color} fill={a.color} fillOpacity={0.3} strokeWidth={1.5} />
                        );
                      }
                      if (a.type === "line") {
                        return (
                          <line key={a.id} x1={a.x1} y1={a.y1} x2={a.x2} y2={a.y2} stroke={a.color} strokeWidth={a.width} strokeLinecap="round" />
                        );
                      }
                      if (a.type === "draw") {
                        const d = a.points
                          .map((p, i) => `${i === 0 ? "M" : "L"} ${p.x} ${p.y}`)
                          .join(" ");
                        return (
                          <path key={a.id} d={d} stroke={a.color} strokeWidth={a.width} fill="none" strokeLinecap="round" strokeLinejoin="round" />
                        );
                      }
                      if (a.type === "image") {
                        return <image key={a.id} href={a.src} x={a.x} y={a.y} width={a.w} height={a.h} />;
                      }
                      return null;
                    })}
                  </svg>
                  {tool !== "select" && (
                    <div className="absolute top-2 right-2 bg-black/70 text-white text-xs px-2 py-1 rounded">
                      {tool === "text" && "Click to place text"}
                      {tool === "draw" && "Click and drag to draw"}
                      {tool === "rect" && "Click and drag to highlight"}
                      {tool === "line" && "Click and drag to draw a line"}
                      {tool === "image" && "Click to choose an image"}
                    </div>
                  )}
                </div>
              ) : (
                <div className="text-gray-500 text-sm flex items-center gap-2 mt-12">
                  <Loader2 className="w-4 h-4 animate-spin" /> Loading page...
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </Layout>
  );
}

function ToolButton({
  active,
  onClick,
  icon,
  label,
}: {
  active: boolean;
  onClick: () => void;
  icon: React.ReactNode;
  label: string;
}) {
  return (
    <button
      onClick={onClick}
      title={label}
      className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded text-sm transition ${
        active ? "bg-primary text-white" : "text-gray-700 hover:bg-gray-100"
      }`}
    >
      {icon}
      <span className="hidden lg:inline">{label}</span>
    </button>
  );
}
