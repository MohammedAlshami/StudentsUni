// Prints the site-wide totals for the content importer, using the same code as
// the site. Usage: npm run --silent derived -- <content folder> > derived.json
import fs from "fs";
import path from "path";
import { computeDerived } from "@/lib/derived";
import type { UniversitySource } from "@/lib/university-detail";

const contentDir = process.argv[2];
if (!contentDir) throw new Error("usage: npm run derived -- <content folder>");
const root = path.join(contentDir, "universities");

const directories = (dir: string) =>
  fs.readdirSync(dir, { withFileTypes: true }).filter((e) => e.isDirectory()).map((e) => e.name).sort();

function readJSON(file: string): unknown {
  return fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, "utf-8")) : null;
}

function readUniversity(slug: string): UniversitySource {
  const dir = path.join(root, slug);
  return {
    slug,
    info: readJSON(path.join(dir, "info.json")) as UniversitySource["info"],
    levels: directories(dir)
      .filter((level) => level !== "_meta")
      .map((level) => {
        const levelDir = path.join(dir, level);
        const files = fs.readdirSync(levelDir).filter((f) => f.endsWith(".json") && f !== "index.json").sort();
        return {
          level,
          index: readJSON(path.join(levelDir, "index.json")),
          details: Object.fromEntries(files.map((f) => [f.slice(0, -".json".length), readJSON(path.join(levelDir, f))])),
        };
      }),
  };
}

process.stdout.write(JSON.stringify(computeDerived(directories(root).map(readUniversity))));
