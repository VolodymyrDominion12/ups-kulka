import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        accent: { DEFAULT: "#f2b6c1", dark: "#e797a9", soft: "#fde8ec" },
        rose: {
          DEFAULT: "#c97b8f",
          deep: "#a3566b",
          // Text on accent-soft chips: rose-deep only reaches 4.37:1 there.
          ink: "#9c4f63",
        },
        // Sale badge background: white 13px text needs 4.5:1 (--rose gives 3.13:1).
        badge: "#ad5f73",
        lavender: { DEFAULT: "#e6dcf5", deep: "#8e74b8" },
        peach: "#fde6d8",
        ink: "#4f2a33",
        muted: "#7f6872",
        line: "#f3e0e6",
        // Interactive borders (inputs, chips, buttons): --line is 1.26:1 on white.
        "line-strong": "#a97f8e",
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
