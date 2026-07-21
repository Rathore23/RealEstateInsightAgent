import { useState } from "react";
import ReactMarkdown from "react-markdown";
import { Message } from "../types";

interface Props {
  message: Message;
}

function formatTime(date: Date): string {
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // clipboard API unavailable (e.g. non-HTTPS dev env) — silently ignore
    }
  }

  return (
    <button
      onClick={handleCopy}
      title="Copy to clipboard"
      className="opacity-0 group-hover:opacity-100 transition-opacity ml-2 text-gray-400 hover:text-gray-600 flex-shrink-0 self-end mb-0.5"
      aria-label="Copy message"
    >
      {copied ? (
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor" className="w-4 h-4 text-green-500">
          <path fillRule="evenodd" d="M16.704 4.153a.75.75 0 01.143 1.052l-8 10.5a.75.75 0 01-1.127.075l-4.5-4.5a.75.75 0 011.06-1.06l3.894 3.893 7.48-9.817a.75.75 0 011.05-.143z" clipRule="evenodd" />
        </svg>
      ) : (
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor" className="w-4 h-4">
          <path fillRule="evenodd" d="M13.887 3.182c.396.037.79.08 1.183.128C16.194 3.45 17 4.414 17 5.517V16.75A2.25 2.25 0 0114.75 19h-9.5A2.25 2.25 0 013 16.75V5.517c0-1.103.806-2.068 1.93-2.207.393-.048.787-.09 1.183-.128A3.001 3.001 0 019 1h2c1.373 0 2.531.923 2.887 2.182zM7.5 4A1.5 1.5 0 019 2.5h2A1.5 1.5 0 0112.5 4v.5h-5V4z" clipRule="evenodd" />
        </svg>
      )}
    </button>
  );
}

export default function MessageBubble({ message }: Props) {
  const isUser = message.role === "user";
  const isError = message.role === "error";
  const isAssistant = message.role === "assistant";

  return (
    <div className={`flex flex-col mb-4 ${isUser ? "items-end" : "items-start"}`}>
      <div className={`flex items-end gap-1 group ${isUser ? "flex-row-reverse" : "flex-row"} max-w-[80%]`}>
        <div
          className={`px-4 py-3 rounded-2xl text-sm shadow-sm ${
            isUser
              ? "bg-blue-600 text-white rounded-br-sm"
              : isError
                ? "bg-red-50 text-red-700 border border-red-200 rounded-bl-sm"
                : "bg-white border border-gray-200 text-gray-800 rounded-bl-sm"
          }`}
        >
          {isAssistant ? (
            <ReactMarkdown
              components={{
                // Paragraphs
                p: ({ children }) => (
                  <p className="mb-2 last:mb-0 leading-relaxed">{children}</p>
                ),
                // Bold
                strong: ({ children }) => (
                  <strong className="font-semibold text-gray-900">{children}</strong>
                ),
                // Ordered list
                ol: ({ children }) => (
                  <ol className="list-decimal list-outside ml-4 mb-2 last:mb-0 space-y-2">{children}</ol>
                ),
                // Unordered list
                ul: ({ children }) => (
                  <ul className="list-disc list-outside ml-4 mb-2 last:mb-0 space-y-1">{children}</ul>
                ),
                // List item
                li: ({ children }) => (
                  <li className="leading-relaxed pl-1">{children}</li>
                ),
                // Headings
                h1: ({ children }) => (
                  <h1 className="text-base font-bold mb-2">{children}</h1>
                ),
                h2: ({ children }) => (
                  <h2 className="text-sm font-semibold mb-1.5">{children}</h2>
                ),
                h3: ({ children }) => (
                  <h3 className="text-sm font-medium mb-1">{children}</h3>
                ),
                // Inline code
                code: ({ children }) => (
                  <code className="bg-gray-100 text-gray-800 px-1 py-0.5 rounded text-xs font-mono">{children}</code>
                ),
                // Horizontal rule
                hr: () => <hr className="my-2 border-gray-200" />,
              }}
            >
              {message.content}
            </ReactMarkdown>
          ) : (
            <span className="leading-relaxed whitespace-pre-wrap break-words">
              {message.content}
            </span>
          )}
        </div>

        {isAssistant && <CopyButton text={message.content} />}
      </div>

      <span className="text-xs text-gray-400 mt-1 px-1">
        {formatTime(message.timestamp)}
      </span>
    </div>
  );
}
