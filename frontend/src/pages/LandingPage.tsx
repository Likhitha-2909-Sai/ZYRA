import React from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  Bot,
  FileSpreadsheet,
  GitCompare,
  Layers,
  Megaphone,
  Mic,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import { BrandLogo } from "@/components/common/BrandLogo";

export const LandingPage: React.FC = () => {
  return (
    <div className="min-h-screen mint-wave-bg text-[#0F172A] overflow-x-hidden flex flex-col">
      {/* Top Navigation Bar matching ZYRA Teal & Mint Aesthetic */}
      <header className="sticky top-0 inset-x-0 z-40 bg-white/80 backdrop-blur-md border-b border-[#D4EDE8]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Link to="/">
            <BrandLogo variant="dark" size="md" showTagline />
          </Link>
          <nav className="hidden md:flex items-center gap-8 text-sm font-medium text-[#475569]">
            <a href="#features" className="hover:text-[#0D7A72] transition">Features</a>
            <a href="#how-it-works" className="hover:text-[#0D7A72] transition">How It Works</a>
            <a href="#technology" className="hover:text-[#0D7A72] transition">Technology</a>
            <a href="#about" className="hover:text-[#0D7A72] transition">About</a>
          </nav>
          <div className="flex items-center gap-3">
            <Link
              to="/login"
              className="text-sm font-semibold text-[#0F172A] px-4 py-2 rounded-full border border-[#CBE7E1] bg-white hover:bg-[#E7F7F3] transition"
            >
              Sign In
            </Link>
            <Link
              to="/register"
              className="text-sm font-semibold px-5 py-2 rounded-full bg-electric-gradient text-white shadow-md shadow-teal-600/25 hover:opacity-95 transition inline-flex items-center gap-1.5"
            >
              Get Started <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* FEATURES */}
      <section id="features" className="py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-10">
            <span className="inline-flex items-center gap-1.5 px-3.5 py-1 rounded-full bg-[#DDF7F2] text-[#0D7A72] text-xs font-bold uppercase tracking-wider border border-[#BCEBE1]">
              <Sparkles className="w-3.5 h-3.5" /> ZYRA Features
            </span>
            <h1 className="text-3xl sm:text-4xl font-extrabold mt-3 text-[#0F172A]">
              Built for <span className="gradient-text-teal">Qualitative Workshop Insights</span>
            </h1>
            <p className="text-sm sm:text-base text-[#5B7083] mt-3">
              Analyze open-ended participant responses across English and Indian languages with semantic themes, aspect sentiment, comparisons, and PDF reporting.
            </p>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-4">
            {[
              { icon: BarChart3, title: "Sentiment Analysis", desc: "Positive, negative, neutral, mixed & aspect-level insights." },
              { icon: GitCompare, title: "Workshop Comparison", desc: "Compare 2+ files guided by your stated comparison motive." },
              { icon: Sparkles, title: "Actionable Insights", desc: "Semantic themes, deduplicated complaints & recommendations." },
              { icon: FileSpreadsheet, title: "Report Downloads", desc: "Multilingual ReportLab PDFs in English, Hindi & Telugu." },
              { icon: Mic, title: "Ask Zyra + Voice", desc: "Unified floating AI assistant with built-in microphone input.", badge: "Unified" },
            ].map((item) => (
              <div key={item.title} className="dashboard-card p-5 hover:-translate-y-1 transition relative">
                {item.badge && (
                  <span className="absolute -top-2.5 right-3 px-2.5 py-0.5 rounded-full bg-[#0D9488] text-white text-[10px] font-bold">
                    {item.badge}
                  </span>
                )}
                <div className="w-10 h-10 rounded-xl bg-[#DDF7F2] text-[#0D7A72] flex items-center justify-center mb-3.5">
                  <item.icon className="w-5 h-5" />
                </div>
                <h2 className="font-bold text-sm text-[#0F172A]">{item.title}</h2>
                <p className="text-xs text-[#5B7083] mt-1.5 leading-relaxed">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section id="how-it-works" className="py-14">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-xl mx-auto mb-10">
            <span className="px-3.5 py-1 rounded-full bg-[#DDF7F2] text-[#0D7A72] text-[11px] font-bold uppercase tracking-wider">
              HOW IT WORKS
            </span>
            <h2 className="text-2xl sm:text-3xl font-extrabold mt-3">
              Get insights in <span className="gradient-text-teal">3 simple steps</span>
            </h2>
          </div>

          <div className="grid md:grid-cols-3 gap-6">
            {[
              {
                num: "1",
                icon: UploadCloud,
                title: "Upload Feedback",
                desc: "Upload a single CSV, Excel, PDF, or Word file (or 2+ files in Comparison Reports) and map columns.",
              },
              {
                num: "2",
                icon: Bot,
                title: "AI Analysis",
                desc: "Let ZYRA classify sentiment, extract aspects, discover semantic themes, and rank complaints.",
              },
              {
                num: "3",
                icon: Layers,
                title: "Explore Insights",
                desc: "Inspect interactive Recharts visualizations, chat with Ask Zyra, and download PDF reports.",
              },
            ].map((step) => (
              <div key={step.num} className="dashboard-card p-6 text-center relative pt-8">
                <div className="w-7 h-7 rounded-full bg-[#0D9488] text-white text-xs font-bold flex items-center justify-center absolute -top-3.5 left-1/2 -translate-x-1/2 shadow">
                  {step.num}
                </div>
                <div className="w-12 h-12 rounded-2xl bg-[#E7F7F3] text-[#0D7A72] flex items-center justify-center mx-auto mb-3.5">
                  <step.icon className="w-6 h-6" />
                </div>
                <h3 className="font-bold text-base text-[#0F172A]">{step.title}</h3>
                <p className="text-xs text-[#5B7083] mt-1.5 leading-relaxed">{step.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* TECHNOLOGY */}
      <section id="technology" className="py-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="dashboard-card p-6 sm:p-8">
            <div className="text-center mb-6">
              <span className="text-xs font-bold uppercase tracking-widest text-[#0D7A72]">Architecture</span>
              <h2 className="text-2xl font-extrabold mt-1">Modern Full-Stack AI Stack</h2>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3.5">
              {[
                { name: "React + TS", role: "Vite & Tailwind" },
                { name: "Recharts", role: "Interactive Charts" },
                { name: "FastAPI", role: "Python REST API" },
                { name: "Configurable LLM", role: "Groq / Grok / OpenAI" },
                { name: "Scikit-Learn", role: "Semantic Clustering" },
                { name: "ReportLab", role: "Multilingual PDFs" },
              ].map((t) => (
                <div key={t.name} className="p-4 rounded-xl bg-[#F4FCFA] border border-[#D4EDE8] text-center">
                  <p className="font-bold text-sm text-[#0F172A]">{t.name}</p>
                  <p className="text-xs text-[#0D7A72] mt-0.5">{t.role}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* CTA BANNER (Inspired by Image 2 "Make every voice count.") */}
      <section id="about" className="py-12">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">
          <div
            className="rounded-3xl p-8 sm:p-10 border border-[#BCEBE1] shadow-glass flex flex-col md:flex-row items-center justify-between gap-6"
            style={{
              background: "linear-gradient(125deg, #DDF7F2 0%, #CFF5ED 55%, #E7FBF7 100%)",
            }}
          >
            <div className="flex items-center gap-5">
              <div className="w-16 h-16 rounded-2xl bg-white/90 text-[#0D7A72] flex items-center justify-center shadow-md shrink-0">
                <Megaphone className="w-8 h-8" />
              </div>
              <div>
                <h2 className="text-2xl sm:text-3xl font-extrabold text-[#0F172A]">Make every voice count.</h2>
                <p className="text-sm text-[#3E5663] mt-1">
                  Start analyzing your workshop feedback today and unlock valuable insights with ZYRA.
                </p>
              </div>
            </div>
            <Link
              to="/register"
              className="px-6 py-3 rounded-full bg-electric-gradient text-white font-bold text-sm shadow-lg shadow-teal-600/25 hover:opacity-95 transition inline-flex items-center gap-2 shrink-0"
            >
              Get Started <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      </section>

      {/* FOOTER */}
      <footer className="mt-auto bg-white/85 border-t border-[#D4EDE8] py-7">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-[#5B7083]">
          <BrandLogo variant="dark" size="sm" showTagline />
          <div className="flex items-center gap-6">
            <a href="#features" className="hover:text-[#0D7A72]">Features</a>
            <a href="#how-it-works" className="hover:text-[#0D7A72]">How It Works</a>
            <a href="#technology" className="hover:text-[#0D7A72]">Technology</a>
          </div>
          <p>© 2026 ZYRA. Every Voice Matters. Every Insight Counts.</p>
        </div>
      </footer>
    </div>
  );
};
