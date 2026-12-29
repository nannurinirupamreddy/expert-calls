import { build } from "esbuild";
import { cpSync, mkdirSync, rmSync } from "node:fs";
rmSync("dist", { recursive: true, force: true });
mkdirSync("dist");
await build({ entryPoints: ["src/main.tsx"], outfile: "dist/app.js", bundle: true, format: "iife", jsx: "automatic", target: "es2020", minify: true });
for (const f of ["index.html", "app.css"]) cpSync(`src/${f}`, `dist/${f}`);
console.log("built web/dist");
