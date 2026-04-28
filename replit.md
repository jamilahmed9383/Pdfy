# Workspace

## Overview

pnpm workspace monorepo using TypeScript. Each package manages its own dependencies.

## Stack

- **Monorepo tool**: pnpm workspaces
- **Node.js version**: 24
- **Package manager**: pnpm
- **TypeScript version**: 5.9
- **API framework**: Express 5
- **Database**: PostgreSQL + Drizzle ORM
- **Validation**: Zod (`zod/v4`), `drizzle-zod`
- **API codegen**: Orval (from OpenAPI spec)
- **Build**: esbuild (CJS bundle)

## Key Commands

- `pnpm run typecheck` — full typecheck across all packages
- `pnpm run build` — typecheck + build all packages
- `pnpm --filter @workspace/api-spec run codegen` — regenerate API hooks and Zod schemas from OpenAPI spec
- `pnpm --filter @workspace/db run push` — push DB schema changes (dev only)
- `pnpm --filter @workspace/api-server run dev` — run API server locally

## Artifacts

- **pdf-tools** (`artifacts/pdf-tools`) — Fully-Python PDF toolkit web app inspired by iLovePDF, built with Streamlit. All processing happens server-side in Python. Tools: Merge, Split, Extract pages, PDF→JPG, PDF→Word (real editable .docx), PDF→PowerPoint (page image + editable text-box overlays), and Edit PDF (freedraw, text, highlight rectangles, lines, image overlay, rotate/delete/reorder pages). Python libraries: `streamlit`, `pypdf`, `pdf2image` (poppler), `pdf2docx`, `python-pptx`, `PyMuPDF` (fitz), `Pillow`, `streamlit-drawable-canvas`. Entry point: `artifacts/pdf-tools/app.py`; ops live in `artifacts/pdf-tools/pdf_ops.py`. Workflow: `streamlit run app.py --server.port 5000 --server.address 0.0.0.0 --server.headless true`. System deps: `poppler` (Nix).

See the `pnpm-workspace` skill for workspace structure, TypeScript setup, and package details.
