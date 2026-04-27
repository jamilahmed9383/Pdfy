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

- **pdf-tools** (`artifacts/pdf-tools`) — Client-side PDF toolkit web app inspired by iLovePDF. All processing runs in the browser. Tools: Merge, Split, Extract pages, PDF→JPG, PDF→Word (DOCX, real text), PDF→PowerPoint (PPTX), and an in-browser PDF Editor (text, freehand drawing, highlight rectangles, lines, image overlay, rotate/delete/reorder pages). Uses pdf-lib, pdfjs-dist, jszip, file-saver, pptxgenjs, docx, react-dropzone, @dnd-kit, sonner.

See the `pnpm-workspace` skill for workspace structure, TypeScript setup, and package details.
