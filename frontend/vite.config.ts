import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  const { HOBBY_API_TARGET } = loadEnv(mode, ".", "HOBBY_");
  const proxy = { "/api": HOBBY_API_TARGET || "http://127.0.0.1:8001" };
  return {
    plugins: [react(), tailwindcss()],
    server: { proxy },
    preview: { proxy },
  };
});
