import { ReactNode } from "react";
import { Link } from "wouter";
import { FileText } from "lucide-react";

export function Layout({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-[100dvh] flex flex-col bg-gray-50">
      <header className="bg-white border-b sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 h-16 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2 text-primary font-bold text-xl">
            <FileText className="w-6 h-6" />
            <span>PDF Tools</span>
          </Link>
          <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-gray-600">
            <Link href="/merge" className="hover:text-primary transition-colors">Merge</Link>
            <Link href="/split" className="hover:text-primary transition-colors">Split</Link>
            <Link href="/extract" className="hover:text-primary transition-colors">Extract</Link>
            <Link href="/edit" className="hover:text-primary transition-colors">Edit</Link>
          </nav>
        </div>
      </header>

      <main className="flex-grow">
        {children}
      </main>

      <footer className="bg-white border-t py-8 mt-auto">
        <div className="max-w-7xl mx-auto px-4 text-center text-sm text-gray-500">
          <p>Built with React & pdf-lib. Runs entirely in your browser.</p>
        </div>
      </footer>
    </div>
  );
}
