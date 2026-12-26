import React, { useEffect, useRef, useState } from "react";
import { Mic, MicOff, Radio, Send, Sparkles, Volume2, VolumeX, Wrench, X } from "lucide-react";
import { useApp } from "../context/AppContext.jsx";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

function stripForSpeech(text) {
  return String(text || "")
    .replace(/\*\*([^*]+)\*\*/g, "$1")
    .replace(/\*([^*]+)\*/g, "$1")
    .replace(/`([^`]+)`/g, "$1")
    .replace(/[#*_~>`]/g, "")
    .replace(/₹\s*/g, "rupees ")
    .replace(/\s+/g, " ")
    .trim();
}

const TOOL_LABELS = {
  search_restaurants: "Searching restaurants",
  get_menu: "Retrieving menu",
  add_to_cart: "Adding item to cart",
  view_cart: "Viewing cart",
  preview_order: "Generating order preview",
  place_order: "Placing order",
  track_order: "Tracking delivery",
  cancel_order: "Cancelling order",
};

function renderFormattedText(text) {
  const parts = String(text || "").split(/(\*\*[^*]+\*\*|`[^`]+`|\*[^*\n]+\*)/g);
  return parts.map((part, i) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={i} className="font-semibold">{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("`") && part.endsWith("`")) {
      return <code key={i} className="rounded bg-slate-200/80 px-1 py-0.5 font-mono text-[11px]">{part.slice(1, -1)}</code>;
    }
    if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
      return <em key={i} className="italic">{part.slice(1, -1)}</em>;
    }
    return <React.Fragment key={i}>{part}</React.Fragment>;
  });
}

export function ChatPanel({ onClose }) {
  const { token, refreshCart, refreshOrders } = useApp();
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content:
        "Hi! I'm **Twiggy Genie**. Tell me what you're craving — for example: *\"Find vegetarian restaurants under ₹500\"*, *\"What is in my cart?\"*, or *\"Preview my order\"*.",
      tool_calls: [],
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [liveConnected, setLiveConnected] = useState(false);
  const [listening, setListening] = useState(false);
  const [voiceOutput, setVoiceOutput] = useState(true);
  const [voiceNotice, setVoiceNotice] = useState("");
  const recognitionRef = useRef(null);

  const speakText = (rawText) => {
    if (!voiceOutput || typeof window === "undefined" || !("speechSynthesis" in window)) return;
    const cleaned = stripForSpeech(rawText);
    if (!cleaned) return;
    try {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(cleaned);
      utterance.lang = "en-IN";
      utterance.rate = 1.02;
      window.speechSynthesis.speak(utterance);
    } catch {
      // ignore synthesis errors in restricted browser contexts
    }
  };

  const toggleVoiceInput = () => {
    const SpeechRecognition =
      typeof window !== "undefined" && (window.SpeechRecognition || window.webkitSpeechRecognition);
    if (!SpeechRecognition) {
      setVoiceNotice("Voice input is not supported in this browser (try Chrome or Edge).");
      return;
    }

    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      setListening(false);
      return;
    }

    setVoiceNotice("");
    const recognition = new SpeechRecognition();
    recognition.lang = "en-IN";
    recognition.interimResults = true;
    recognition.continuous = false;

    let finalTranscript = "";
    recognition.onstart = () => setListening(true);
    recognition.onresult = (event) => {
      let interim = "";
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const piece = event.results[i][0].transcript;
        if (event.results[i].isFinal) {
          finalTranscript += piece;
        } else {
          interim += piece;
        }
      }
      setInput((finalTranscript + interim).trim());
    };
    recognition.onerror = (event) => {
      setListening(false);
      setVoiceNotice(`Mic error: ${event.error || "unavailable"}. Check browser mic permission.`);
    };
    recognition.onend = () => {
      setListening(false);
    };

    recognitionRef.current = recognition;
    recognition.start();
  };

  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        try {
          recognitionRef.current.stop();
        } catch {
          // ignore
        }
      }
      if (typeof window !== "undefined" && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  // G3: Subscribe to live order tracking updates pushed into chat via SSE
  useEffect(() => {
    if (!token) return;
    const es = new EventSource(`${API_BASE}/api/orders/stream?token=${encodeURIComponent(token)}`);
    es.addEventListener("connected", () => setLiveConnected(true));
    es.addEventListener("order_update", (e) => {
      try {
        const data = JSON.parse(e.data);
        setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            content: `📦 **Live Order Update** — \`${data.order_id}\` (${data.restaurant_name}) is now **${data.status}**${data.eta_minutes ? ` · ETA ~${data.eta_minutes} min` : ""}.`,
            tool_calls: [],
            isLiveEvent: true,
          },
        ]);
        refreshOrders(token);
      } catch {
        // ignore malformed event
      }
    });
    es.onerror = () => setLiveConnected(false);
    return () => {
      setLiveConnected(false);
      es.close();
    };
  }, [token, refreshOrders]);

  // G1: Stream replies and readable tool-call traces over SSE
  const sendMessage = async (e) => {
    e.preventDefault();
    const text = input.trim();
    if (!text || !token || loading) return;

    const history = messages
      .filter((m) => !m.isLiveEvent)
      .map((m) => ({ role: m.role, content: m.content }));
    const assistantIndex = messages.length + 1;
    setMessages((prev) => [
      ...prev,
      { role: "user", content: text, tool_calls: [] },
      { role: "assistant", content: "", tool_calls: [] },
    ]);
    setInput("");
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE}/api/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ message: text, history }),
      });
      if (!res.ok || !res.body) {
        throw new Error(`Stream request failed (${res.status})`);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let fullReply = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() || "";

        for (const block of events) {
          const lines = block.split("\n");
          let evName = "message";
          let dataLine = "";
          for (const line of lines) {
            if (line.startsWith("event:")) evName = line.slice(6).trim();
            if (line.startsWith("data:")) dataLine += line.slice(5).trim();
          }
          if (!dataLine) continue;
          const parsed = JSON.parse(dataLine);

          if (evName === "tool_call") {
            setMessages((prev) =>
              prev.map((m, i) =>
                i === assistantIndex ? { ...m, tool_calls: [...(m.tool_calls || []), parsed] } : m
              )
            );
          } else if (evName === "token") {
            fullReply += parsed.text || "";
            setMessages((prev) =>
              prev.map((m, i) =>
                i === assistantIndex ? { ...m, content: (m.content || "") + (parsed.text || "") } : m
              )
            );
          }
        }
      }
      speakText(fullReply);
      await Promise.all([refreshCart(token), refreshOrders(token)]);
    } catch (err) {
      setMessages((prev) =>
        prev.map((m, i) =>
          i === assistantIndex ? { ...m, content: `Error: ${err.message}` } : m
        )
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-[560px] flex-col rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="flex items-center gap-2 border-b border-slate-200 px-4 py-3">
        <Sparkles className="h-4 w-4 text-brand-500" />
        <h2 className="text-sm font-bold text-slate-900">Genie AI Assistant</h2>
        <button
          type="button"
          onClick={() => {
            const next = !voiceOutput;
            setVoiceOutput(next);
            if (!next && typeof window !== "undefined" && "speechSynthesis" in window) {
              window.speechSynthesis.cancel();
            }
          }}
          title={voiceOutput ? "Mute voice replies" : "Enable voice replies"}
          aria-label={voiceOutput ? "Mute voice replies" : "Enable voice replies"}
          className={`ml-auto inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-medium transition ${
            voiceOutput ? "bg-brand-50 text-brand-700" : "bg-slate-100 text-slate-500"
          }`}
        >
          {voiceOutput ? <Volume2 className="h-3 w-3" /> : <VolumeX className="h-3 w-3" />}
          {voiceOutput ? "Voice On" : "Muted"}
        </button>
        <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-medium ${liveConnected ? "bg-emerald-50 text-emerald-700" : "bg-slate-100 text-slate-600"}`}>
          <Radio className="h-2.5 w-2.5" />
          {liveConnected ? "Live SSE" : "MCP Mode"}
        </span>
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            aria-label="Close Genie AI popup"
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        {messages.map((msg, idx) => (
          <div key={idx} className={`flex flex-col ${msg.role === "user" ? "items-end" : "items-start"}`}>
            {msg.tool_calls?.length > 0 && (
              <div className="mb-1.5 flex flex-wrap gap-1">
                {msg.tool_calls.map((tc, tIdx) => (
                  <span
                    key={tIdx}
                    className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-medium ${
                      tc.status === "error" ? "bg-rose-50 text-rose-700" : "bg-sky-50 text-sky-700"
                    }`}
                  >
                    <Wrench className="h-2.5 w-2.5" />
                    {TOOL_LABELS[tc.tool] || tc.tool}
                  </span>
                ))}
              </div>
            )}
            <div
              className={`max-w-[88%] whitespace-pre-wrap rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed ${
                msg.role === "user"
                  ? "bg-slate-900 text-white"
                  : "border border-slate-200 bg-slate-50 text-slate-800"
              }`}
            >
              {renderFormattedText(msg.content)}
            </div>
          </div>
        ))}
        {loading && (
          <div className="text-xs text-slate-500">Thinking and executing MCP tools...</div>
        )}
      </div>

      {voiceNotice && (
        <div className="border-t border-amber-200 bg-amber-50 px-3 py-1.5 text-[11px] text-amber-800">
          {voiceNotice}
        </div>
      )}
      <form onSubmit={sendMessage} className="flex gap-2 border-t border-slate-200 p-3">
        <button
          type="button"
          onClick={toggleVoiceInput}
          title={listening ? "Stop listening" : "Speak your order (en-IN)"}
          aria-label={listening ? "Stop listening" : "Speak your order"}
          className={`inline-flex items-center justify-center rounded-xl border px-3 py-2 transition ${
            listening
              ? "animate-pulse border-rose-500 bg-rose-500 text-white"
              : "border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
          }`}
        >
          {listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
        </button>
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={listening ? "Listening..." : "Ask or speak to Genie..."}
          className="flex-1 rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-brand-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          aria-label="Send message"
          className="inline-flex items-center justify-center rounded-xl bg-brand-500 px-3.5 py-2 text-white hover:bg-brand-600 disabled:opacity-50"
        >
          <Send className="h-4 w-4" />
        </button>
      </form>
    </div>
  );
}
