import { Layout } from "@/components/layout";
import { Link } from "wouter";
import { Card, CardContent } from "@/components/ui/card";
import {
  FileCode2,
  FileImage,
  FilePlus2,
  FileText,
  Images,
  Layers,
  Scissors,
  PenTool,
} from "lucide-react";

const tools = [
  {
    title: "Merge PDF",
    description: "Combine multiple PDFs into one unified document.",
    icon: Layers,
    href: "/merge",
    color: "text-blue-500",
    bg: "bg-blue-50",
  },
  {
    title: "Split PDF",
    description: "Separate one page or a whole set for easy conversion into independent PDF files.",
    icon: Scissors,
    href: "/split",
    color: "text-orange-500",
    bg: "bg-orange-50",
  },
  {
    title: "Extract Pages",
    description: "Get a new document containing only the desired pages.",
    icon: FilePlus2,
    href: "/extract",
    color: "text-green-500",
    bg: "bg-green-50",
  },
  {
    title: "PDF to JPG",
    description: "Convert each PDF page into a JPG or extract all images contained in a PDF.",
    icon: Images,
    href: "/pdf-to-jpg",
    color: "text-yellow-500",
    bg: "bg-yellow-50",
  },
  {
    title: "PDF to Word",
    description: "Easily convert your PDF files into easy to edit DOCX documents.",
    icon: FileText,
    href: "/pdf-to-word",
    color: "text-blue-600",
    bg: "bg-blue-50",
  },
  {
    title: "PDF to PowerPoint",
    description: "Turn your PDF files into easy to edit PPTX slideshows.",
    icon: FileCode2,
    href: "/pdf-to-powerpoint",
    color: "text-orange-600",
    bg: "bg-orange-50",
  },
  {
    title: "Edit PDF",
    description: "Add text, images, shapes or freehand annotations to a PDF document.",
    icon: PenTool,
    href: "/edit",
    color: "text-purple-500",
    bg: "bg-purple-50",
  },
];

export default function Home() {
  return (
    <Layout>
      <div className="py-16 md:py-24 max-w-5xl mx-auto text-center px-6">
        <h1 className="text-4xl md:text-6xl font-bold tracking-tight text-gray-900 mb-6">
          Every tool you need to work with PDFs in one place
        </h1>
        <p className="text-lg md:text-xl text-gray-600 mb-12 max-w-3xl mx-auto">
          All processing happens locally in your browser. No files are uploaded to any server. Fast, secure, and completely free.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 text-left">
          {tools.map((tool) => (
            <Link key={tool.title} href={tool.href}>
              <Card className="h-full hover:shadow-lg transition-shadow cursor-pointer border-transparent hover:border-gray-200 hover-elevate">
                <CardContent className="p-6 flex flex-col h-full">
                  <div className={`w-12 h-12 rounded-lg flex items-center justify-center mb-4 ${tool.bg}`}>
                    <tool.icon className={`w-6 h-6 ${tool.color}`} />
                  </div>
                  <h3 className="text-xl font-semibold mb-2">{tool.title}</h3>
                  <p className="text-gray-600 flex-grow">{tool.description}</p>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      </div>
    </Layout>
  );
}
