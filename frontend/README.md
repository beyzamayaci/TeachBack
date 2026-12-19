# TeachBack frontend

React + TypeScript + Vite. Plain CSS built from the design system (paper, ink, plum, lime; Bricolage Grotesque, Plus Jakarta Sans, Instrument Serif).

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173, /api is proxied to http://localhost:8000
npm run build      # type-check + production build
```

Start the backend first (see `backend/README.md`). To point at another backend, set `VITE_BACKEND_URL` (dev proxy) or `VITE_API_URL` (built app).

## Screens
Landing, Sign up / Log in, Home (dashboard), Courses, Course detail (materials, concepts), Assistant, TeachBack (explain, follow-up, apply), Feedback, Learning path and progress.

## First sign-up popup
After the very first sign-up, a "learning history" popup asks for university, department, year, semester and courses passed or failed. Everything is optional and it shows only once per account. The answers are stored in the browser (`localStorage`) because the backend has no table for them yet.

## Not in the UI (the backend does not support it)
XP and level, and the "inferred by AI" link badge on the concept map.
