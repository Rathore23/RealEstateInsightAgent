import { useEffect, useRef, useState } from "react";
import { v4 as uuidv4 } from "uuid";
import { sendQuery, ApiException } from "../api/queryApi";
import { Message } from "../types";
import InputBar from "./InputBar";
import MessageBubble from "./MessageBubble";

// ── Constants ──────────────────────────────────────────────────────────────

const STORAGE_KEY = "proppie_chat_history";

const WELCOME_MESSAGE: Message = {
  id: "welcome",
  role: "assistant",
  content:
    "Hi! I'm your PropPie Real Estate Agent. Ask me anything about our commercial property portfolio — yields, ESG scores, occupancy rates, and more.",
  timestamp: new Date(),
};

const SUGGESTED_QUERIES = [
  "Which properties in Mumbai have yield above 10%?",
  "What is the average ESG score of data centers?",
  "List all properties with occupancy rate above 90%",
  "Which tenant has the highest ESG score?",
];

// ── Helpers ────────────────────────────────────────────────────────────────

function loadMessages(): Message[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [WELCOME_MESSAGE];
    const parsed = JSON.parse(raw) as Array<
      Omit<Message, "timestamp"> & { timestamp: string }
    >;
    if (parsed.length === 0) return [WELCOME_MESSAGE];
    return parsed.map((m) => ({ ...m, timestamp: new Date(m.timestamp) }));
  } catch {
    return [WELCOME_MESSAGE];
  }
}

// ── Sub-components ─────────────────────────────────────────────────────────

function TypingIndicator() {
  return (
    <div className="flex items-start mb-3">
      <div className="bg-gray-100 rounded-2xl rounded-bl-sm px-4 py-3 shadow-sm">
        <div className="flex gap-1 items-center h-4">
          <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce [animation-delay:0ms]" />
          <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce [animation-delay:150ms]" />
          <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce [animation-delay:300ms]" />
        </div>
      </div>
    </div>
  );
}

interface SuggestedQueriesProps {
  onSelect: (query: string) => void;
}

function SuggestedQueries({ onSelect }: SuggestedQueriesProps) {
  return (
    <div className="mb-6">
      <p className="text-xs text-gray-400 mb-2 text-center">Try asking…</p>
      <div className="flex flex-wrap gap-2 justify-center">
        {SUGGESTED_QUERIES.map((q) => (
          <button
            key={q}
            onClick={() => onSelect(q)}
            className="text-xs px-3 py-1.5 rounded-full border border-blue-200 bg-blue-50 text-blue-700 hover:bg-blue-100 hover:border-blue-300 transition-colors cursor-pointer"
          >
            {q}
          </button>
        ))}
      </div>
    </div>
  );
}

// ── Main Component ─────────────────────────────────────────────────────────

export default function ChatWindow() {
  const [messages, setMessages] = useState<Message[]>(loadMessages);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  // Persist to localStorage whenever messages change
  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(messages));
  }, [messages]);

  // Auto-scroll to bottom
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  async function handleSend(question?: string) {
    const text = (question ?? input).trim();
    if (!text || isLoading) return;

    const userMessage: Message = {
      id: uuidv4(),
      role: "user",
      content: text,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setIsLoading(true);

    try {
      const data = await sendQuery(text);
      const aiMessage: Message = {
        id: uuidv4(),
        role: "assistant",
        content: data.answer,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, aiMessage]);
    } catch (err) {
      const errorMessage: Message = {
        id: uuidv4(),
        role: "error",
        content:
          err instanceof ApiException
            ? err.message
            : "Something went wrong. Please try again.",
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  }

  function handleChipClick(query: string) {
    handleSend(query);
  }

  function handleClearHistory() {
    setMessages([{ ...WELCOME_MESSAGE, timestamp: new Date() }]);
  }

  const showSuggestions = messages.length === 1;

  return (
    <div className="flex flex-col h-full">
      {/* Message list */}
      <div className="flex-1 overflow-y-auto px-4 py-4">
        <div className="max-w-3xl mx-auto">

          {/* Clear history link — only when there's actual history */}
          {messages.length > 1 && (
            <div className="flex justify-center mb-3">
              <button
                onClick={handleClearHistory}
                className="text-xs text-gray-400 hover:text-red-400 transition-colors"
              >
                Clear history
              </button>
            </div>
          )}

          {messages.map((msg) => (
            <MessageBubble key={msg.id} message={msg} />
          ))}

          {/* Suggested queries — visible only on fresh chat */}
          {showSuggestions && (
            <SuggestedQueries onSelect={handleChipClick} />
          )}

          {isLoading && <TypingIndicator />}
          <div ref={bottomRef} />
        </div>
      </div>

      {/* Input */}
      <InputBar
        value={input}
        onChange={setInput}
        onSend={() => handleSend()}
        isLoading={isLoading}
      />
    </div>
  );
}
