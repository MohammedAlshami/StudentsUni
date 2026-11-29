# University Finder / StudentsUni

A Next.js web app to explore Malaysian university programs by field, level,
duration, fees, and accreditation. Content is stored in MongoDB and served by the
read-only API in `api/` (see `api/README.md`).

## Features

- Filter programs by **field, university, level, fee, duration, accreditation**
- Content from a FastAPI + MongoDB backend; pages are cached on first visit
- Mobile-friendly UI
- Built with Next.js 15 + Tailwind

## Getting started

```bash
npm install
npm run dev:db   # http://localhost:3000, needs SSH access to the content server
```

## Project layout

```
src/                # app + components
api/                # content API, importer and server setup
```

## Notes

The site needs `CONTENT_API_URL` and `CONTENT_API_KEY` to run and build.
