import { defineConfig } from "vite"; import react from "@vitejs/plugin-react"; import { viteSingleFile } from "vite-plugin-singlefile";
const proxy = { "/api": { target: "http://127.0.0.1:8000", rewrite: (p: string) => p.replace(/^\/api/, "") } };
export default defineConfig({ server: { proxy }, plugins: (globalThis as any).process?.env?.VITE_MOCK ? [react(), viteSingleFile()] : [react()] });
