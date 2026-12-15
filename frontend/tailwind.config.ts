import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        accent: { DEFAULT: "#f2b6c1", dark: "#e797a9", soft: "#fde8ec" },
        rose: { DEFAULT: "#c97b8f", deep: "#a3566b" },
        lavender: { DEFAULT: "#e6dcf5", deep: "#8e74b8" },
        peach: "#fde6d8",
        ink: "#4f2a33",
        muted: "#7f6872",
        line: "#f3e0e6",
        surface: "#fffafb",
      },
      fontFamily: {
        display: ["var(--font-comfortaa)", "Manrope", "system-ui", "sans-serif"],
        body: ["var(--font-manrope)", "system-ui", "sans-serif"],
        // Italic accent words in slider headlines (specs/018-home-slider).
        accent: ["var(--font-cormorant)", "Georgia", "serif"],
      },
      borderRadius: { photo: "22px", panel: "28px" },
      boxShadow: {
        pop: "0 18px 40px -18px rgba(163, 86, 107, 0.35)",
        soft: "0 10px 30px -14px rgba(163, 86, 107, 0.25)",
      },
    },
  },
  plugins: [],
};

export default config;
