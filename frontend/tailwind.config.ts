import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        display: ["Plus Jakarta Sans", "Inter", "system-ui", "sans-serif"],
      },
      colors: {
        midnight: "#071E1D",
        violetDark: "#0B5550",
        electric: "#0D9488",
        lavender: "#5EEAD4",
        softPink: "#2DD4BF",
        surfaceLight: "#F2FBF9",
        ink: "#0F172A",
        mutedInk: "#5B7083",
        positive: "#16A34A",
        negative: "#E35D6A",
        neutralTone: "#F59E0B",
      },
      backgroundImage: {
        "brand-gradient": "linear-gradient(125deg, #094D48 0%, #0D837A 55%, #19B5A6 100%)",
        "electric-gradient": "linear-gradient(135deg, #0D7A72 0%, #14B8A6 100%)",
        "mint-canvas":
          "radial-gradient(circle at 85% 12%, rgba(45, 212, 191, 0.22), transparent 40%), radial-gradient(circle at 15% 85%, rgba(20, 184, 166, 0.16), transparent 42%), linear-gradient(135deg, #F4FCFA 0%, #E6F7F4 50%, #F9FFFE 100%)",
      },
      boxShadow: {
        glass: "0 8px 32px rgba(13, 122, 114, 0.12)",
        card: "0 4px 24px rgba(15, 118, 110, 0.06)",
      },
    },
  },
  plugins: [],
};

export default config;
