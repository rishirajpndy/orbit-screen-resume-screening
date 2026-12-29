import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-inter)", "Inter", "Helvetica Neue", "Arial", "sans-serif"],
      },
      colors: {
        orbit: {
          bg: "#000000",
          surface: "rgba(255, 255, 255, 0.04)",
          glass: "rgba(255, 255, 255, 0.08)",
          line: "rgba(255, 255, 255, 0.14)",
          muted: "rgba(255, 255, 255, 0.50)",
          nav: "rgba(255, 255, 255, 0.91)",
        },
      },
      borderRadius: {
        btn: "10px",
      },
    },
  },
  plugins: [],
};

export default config;
