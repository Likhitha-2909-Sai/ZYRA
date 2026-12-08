import React, { useEffect, useRef, useState } from "react";
import {
  Bot,
  Loader2,
  Mic,
  MicOff,
  Send,
  Trash2,
  User,
  Volume2,
  VolumeX,
} from "lucide-react";
import { api, extractApiError } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import type { AnalysisData, ChatMessage } from "@/types";
import { BrandLogo } from "@/components/common/BrandLogo";

interface SpeechRecognitionEventLike {
  results: ArrayLike<ArrayLike<{ transcript: string }>>;
}

interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: ((e: SpeechRecognitionEventLike) => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

const VOICE_BCP47: Record<string, string> = {
  en: "en-IN",
  te: "te-IN",
  hi: "hi-IN",
  ta: "ta-IN",
  kn: "kn-IN",
  ml: "ml-IN",
};

const SUGGESTED_QUESTIONS = [
  "What are the most common complaints?",
  "How do I upload two datasets to compare?",
  "What did participants appreciate most?",
  "How can I improve my workshop?",
];

function cleanHumanText(raw: string): string {
  if (!raw) return "";
  return raw
    .replace(/^\s{0,3}#{1,6}\s+/gm, "")
    .replace(/\*{1,3}([^*\n]+)\*{1,3}/g, "$1")
    .replace(/_{1,2}([^_\n]+)_{1,2}/g, "$1")
    .replace(/^\s*[\*\-]\s+/gm, "• ")
    .replace(/[*`]/g, "")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

function cleanForSpeech(raw: string): string {
  return cleanHumanText(raw)
    .replace(/•\s*/g, ". ")
    .replace(/\s+/g, " ")
    .trim();
}

interface ZyraChatPanelProps {
  compact?: boolean;
}

function detectSpeechBcp47(text: string, fallbackLang: string): { bcp47: string; shortCode: string } {
  if (/[\u0C00-\u0C7F]/.test(text)) return { bcp47: "te-IN", shortCode: "te" };
  if (/[\u0900-\u097F]/.test(text)) return { bcp47: "hi-IN", shortCode: "hi" };
  if (/[\u0B80-\u0BFF]/.test(text)) return { bcp47: "ta-IN", shortCode: "ta" };
  if (/[\u0C80-\u0CFF]/.test(text)) return { bcp47: "kn-IN", shortCode: "kn" };
  if (/[\u0D00-\u0D7F]/.test(text)) return { bcp47: "ml-IN", shortCode: "ml" };
  const code = (fallbackLang || "en").toLowerCase();
  return { bcp47: VOICE_BCP47[code] || "en-IN", shortCode: code };
}

export const ZyraChatPanel: React.FC<ZyraChatPanelProps> = ({ compact = false }) => {
  const { language, health, t } = useAuth();
  const { notify } = useToast();
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);

  const [analyses, setAnalyses] = useState<AnalysisData[]>([]);
  const [scope, setScope] = useState<"current" | "selected" | "all">("current");
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);

  const [listening, setListening] = useState(false);
  const [autoSpeak, setAutoSpeak] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);

  const SpeechRecognitionCtor =
    typeof window !== "undefined"
      ? ((window as unknown as Record<string, unknown>).SpeechRecognition ||
          (window as unknown as Record<string, unknown>).webkitSpeechRecognition)
      : null;

  const speechSupported = Boolean(SpeechRecognitionCtor);
  const ttsSupported = typeof window !== "undefined" && "speechSynthesis" in window;

  useEffect(() => {
    if (!ttsSupported) return;
    const loadVoices = () => {
      const list = window.speechSynthesis.getVoices();
      if (list.length > 0) setVoices(list);
    };
    loadVoices();
    window.speechSynthesis.addEventListener("voiceschanged", loadVoices);
    return () => {
      window.speechSynthesis.removeEventListener("voiceschanged", loadVoices);
    };
  }, [ttsSupported]);

  useEffect(() => {
    Promise.all([
      api.get<AnalysisData[]>("/analysis"),
      api.get<ChatMessage[]>("/chat/history"),
    ])
      .then(([aRes, hRes]) => {
        setAnalyses(aRes.data);
        if (aRes.data.length > 0) setSelectedIds([aRes.data[0].analysis_id]);
        setMessages(hRes.data);
      })
      .catch(() => {});

    return () => {
      if (ttsSupported) window.speechSynthesis.cancel();
      recognitionRef.current?.stop();
    };
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  const speakText = (text: string) => {
    const clean = cleanForSpeech(text);
    if (!ttsSupported || !clean) return;
    window.speechSynthesis.cancel();

    const available = voices.length > 0 ? voices : window.speechSynthesis.getVoices();
    const { bcp47, shortCode } = detectSpeechBcp47(clean, language || "en");

    const matchingVoices = available.filter(
      (v) =>
        v.lang.toLowerCase() === bcp47.toLowerCase() ||
        v.lang.toLowerCase().startsWith(`${shortCode}-`) ||
        v.lang.toLowerCase() === shortCode
    );
    const preferredVoice =
      matchingVoices.find((v) => /natural|google|online|microsoft/i.test(v.name)) ||
      matchingVoices[0] ||
      null;

    if (shortCode !== "en" && !preferredVoice) {
      notify(
        "Regional speech voice unavailable",
        `Your browser has no installed voice for '${bcp47}', so it cannot pronounce non-English script. Open ZYRA in Microsoft Edge (built-in Indian Online Natural voices) or install the Windows speech pack for this language.`,
        "info"
      );
      return;
    }

    const utter = new SpeechSynthesisUtterance(clean);
    if (preferredVoice) {
      utter.voice = preferredVoice;
      utter.lang = preferredVoice.lang;
    } else {
      utter.lang = bcp47;
    }
    utter.onstart = () => setSpeaking(true);
    utter.onend = () => setSpeaking(false);
    utter.onerror = () => setSpeaking(false);
    window.speechSynthesis.speak(utter);
  };

  const stopSpeaking = () => {
    if (ttsSupported) window.speechSynthesis.cancel();
    setSpeaking(false);
  };

  const toggleMic = () => {
    if (!SpeechRecognitionCtor) {
      notify(
        "Voice input unavailable",
        "Your browser does not support Web Speech Recognition. Please type your question below.",
        "info"
      );
      return;
    }
    if (listening) {
      recognitionRef.current?.stop();
      setListening(false);
      return;
    }
    const Ctor = SpeechRecognitionCtor as new () => SpeechRecognitionLike;
    const rec = new Ctor();
    rec.lang = VOICE_BCP47[language || "en"] || "en-IN";
    rec.interimResults = true;
    rec.continuous = false;

    rec.onresult = (event) => {
      let text = "";
      for (let i = 0; i < event.results.length; i++) {
        text += event.results[i][0].transcript + " ";
      }
      setInput(text.trim());
    };
    rec.onerror = (ev) => {
      setListening(false);
      notify("Microphone error", ev.error || "Could not capture speech.", "error");
    };
    rec.onend = () => setListening(false);

    recognitionRef.current = rec;
    setListening(true);
    rec.start();
  };

  const sendMessage = async (text?: string) => {
    const query = (text ?? input).trim();
    if (!query || sending) return;
    setInput("");
    setSending(true);
    stopSpeaking();
    try {
      const res = await api.post<ChatMessage>("/chat", {
        message: query,
        scope,
        analysis_ids: scope === "all" ? [] : selectedIds,
        language: language || "en",
      });
      setMessages((prev) => [...prev, res.data]);
      if (autoSpeak) speakText(res.data.response);
    } catch (err) {
      notify("Ask Zyra error", extractApiError(err), "error");
    } finally {
      setSending(false);
    }
  };

  const handleClear = async () => {
    try {
      await api.delete("/chat/history");
      setMessages([]);
      notify("Chat history cleared", undefined, "info");
    } catch (err) {
      notify("Could not clear history", extractApiError(err), "error");
    }
  };

  return (
    <div className="flex flex-col h-full">
      {/* Context Controls */}
      <div className={`${compact ? "p-3" : "p-4"} border-b border-[#D4EDE8] dark:border-[#1B423F] space-y-2 bg-[#F8FEFC] dark:bg-[#081A18]`}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          {!compact ? <BrandLogo variant="auto" size="sm" showTagline /> : <span className="text-[11px] font-semibold text-[#0D7A72]">Report Context</span>}
          <div className="flex items-center gap-2">
            {ttsSupported && (
              <button
                type="button"
                onClick={() => {
                  if (speaking) stopSpeaking();
                  else setAutoSpeak((v) => !v);
                }}
                className={`px-2.5 py-1 rounded-full text-[11px] font-semibold flex items-center gap-1 border ${
                  autoSpeak || speaking
                    ? "bg-[#DDF7F2] border-[#0D9488] text-[#0D7A72]"
                    : "border-[#D4EDE8] dark:border-[#1B423F] text-[#5B7083]"
                }`}
              >
                {speaking ? <VolumeX className="w-3.5 h-3.5" /> : <Volume2 className="w-3.5 h-3.5" />}
                {speaking ? "Stop" : autoSpeak ? "Voice On" : "Voice Off"}
              </button>
            )}
            <button
              type="button"
              onClick={handleClear}
              className="px-2.5 py-1 rounded-full border border-[#D4EDE8] dark:border-[#1B423F] text-[11px] font-semibold flex items-center gap-1 hover:text-[#E35D6A]"
            >
              <Trash2 className="w-3 h-3" /> {t("clear_chat")}
            </button>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
          {(["current", "selected", "all"] as const).map((sc) => (
            <button
              key={sc}
              type="button"
              onClick={() => setScope(sc)}
              className={`px-2.5 py-1 rounded-full font-semibold capitalize transition ${
                scope === sc
                  ? "bg-[#0D9488] text-white"
                  : "bg-white dark:bg-[#0C2220] border border-[#D4EDE8] dark:border-[#1B423F]"
              }`}
            >
              {sc === "current" ? t("current_report") : sc === "selected" ? t("selected_reports") : t("all_reports")}
            </button>
          ))}
          {scope === "current" && analyses.length > 0 && (
            <select
              value={selectedIds[0] || ""}
              onChange={(e) => setSelectedIds([e.target.value])}
              className="px-2.5 py-1 rounded-full border border-[#D4EDE8] dark:border-[#1B423F] bg-white dark:bg-[#0C2220] max-w-[190px] truncate"
            >
              {analyses.map((a) => (
                <option key={a.analysis_id} value={a.analysis_id}>
                  {a.event_title} {a.phase_name ? `(${a.phase_name})` : ""}
                </option>
              ))}
            </select>
          )}
        </div>
      </div>

      {/* Chat Stream */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-white dark:bg-[#0C2220]">
        {messages.length === 0 && (
          <div className="space-y-3">
            <div className="flex items-start gap-2">
              <div className="w-7 h-7 rounded-full bg-electric-gradient text-white flex items-center justify-center shrink-0">
                <Bot className="w-3.5 h-3.5" />
              </div>
              <div className="rounded-2xl rounded-tl-sm bg-[#EEF2FF] dark:bg-[#12302D] text-[#0F172A] dark:text-[#ECFDF9] px-3.5 py-2.5 text-xs leading-relaxed">
                {t("ask_zyra_welcome")}
              </div>
            </div>

            <div className="space-y-1.5 pl-9">
              {SUGGESTED_QUESTIONS.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => sendMessage(q)}
                  className="w-full text-left text-xs px-3.5 py-2 rounded-xl bg-[#EBF6FA] dark:bg-[#102B29] text-[#0B5550] dark:text-[#CCFBF1] hover:bg-[#DDF7F2] dark:hover:bg-[#153A37] transition font-medium"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m) => (
          <div key={m.chat_id} className="space-y-2.5">
            <div className="flex justify-end gap-2">
              <div className="max-w-[82%] rounded-2xl rounded-tr-sm bg-[#0B5550] text-white px-3.5 py-2.5 text-xs sm:text-sm">
                {m.message}
              </div>
              <div className="w-7 h-7 rounded-full bg-[#DDF7F2] text-[#0D7A72] flex items-center justify-center shrink-0">
                <User className="w-3.5 h-3.5" />
              </div>
            </div>

            <div className="flex justify-start gap-2">
              <div className="w-7 h-7 rounded-full bg-electric-gradient text-white flex items-center justify-center shrink-0">
                <Bot className="w-3.5 h-3.5" />
              </div>
              <div className="max-w-[84%] rounded-2xl rounded-tl-sm bg-[#EEF2FF] dark:bg-[#12302D] border border-[#DCE7E5] dark:border-[#1B423F] px-3.5 py-2.5 text-xs sm:text-sm space-y-2">
                <p className="whitespace-pre-wrap leading-relaxed">{cleanHumanText(m.response)}</p>
                {ttsSupported && (
                  <button
                    type="button"
                    onClick={() => speakText(m.response)}
                    className="text-[11px] text-[#0D7A72] dark:text-[#5EEAD4] font-semibold flex items-center gap-1 hover:underline"
                  >
                    <Volume2 className="w-3 h-3" /> Read aloud
                  </button>
                )}
                {m.sources && m.sources.length > 0 && (
                  <div className="pt-1.5 border-t border-[#CBE7E1] dark:border-[#1B423F]">
                    <p className="text-[10px] font-bold text-[#0D7A72] dark:text-[#5EEAD4] mb-1">
                      Retrieved Feedback Evidence:
                    </p>
                    {m.sources.slice(0, 2).map((s, idx) => (
                      <p key={idx} className="text-[11px] text-[#5B7083] dark:text-[#CCFBF1]/75 italic">
                        [{s.sentiment || "feedback"}] &ldquo;{s.original_response}&rdquo;
                      </p>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        ))}

        {sending && (
          <div className="flex items-center gap-2 text-xs text-[#0D9488]">
            <Loader2 className="w-4 h-4 animate-spin" /> Zyra is analyzing...
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input Bar + Microphone + Footer */}
      <div className="border-t border-[#D4EDE8] dark:border-[#1B423F] bg-white dark:bg-[#0C2220] p-3 space-y-1.5">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage();
          }}
          className="flex items-center gap-2"
        >
          <button
            type="button"
            onClick={toggleMic}
            title={
              speechSupported
                ? listening
                  ? "Stop voice capture"
                  : "Speak your question"
                : "Browser voice input unavailable"
            }
            className={`p-2.5 rounded-full border transition shrink-0 ${
              listening
                ? "bg-[#E35D6A] text-white border-[#E35D6A] animate-pulse"
                : "bg-[#F4FCFA] dark:bg-[#071615] border-[#D4EDE8] dark:border-[#1B423F] text-[#0D7A72] hover:border-[#0D9488]"
            }`}
          >
            {listening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
          </button>

          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={listening ? "Listening..." : t("ask_zyra_placeholder")}
            className="flex-1 px-4 py-2 rounded-full bg-[#F4FCFA] dark:bg-[#071615] border border-[#D4EDE8] dark:border-[#1B423F] text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-[#0D9488]"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="w-9 h-9 rounded-full bg-electric-gradient text-white flex items-center justify-center disabled:opacity-50 shrink-0"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
        <p className="text-[10px] text-center text-[#5B7083]">
          Powered by ZYRA AI • {health?.llm_provider || "Groq"}
        </p>
      </div>
    </div>
  );
};
