import { Message } from "../types";

interface Props {
  message: Message;
}

function formatTime(date: Date): string {
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export default function MessageBubble({ message }: Props) {
  const isUser = message.role === "user";
  const isError = message.role === "error";

  return (
    <div
      className={`flex flex-col mb-3 ${isUser ? "items-end" : "items-start"}`}
    >
      <div
        className={`max-w-[75%] px-4 py-3 rounded-2xl text-sm leading-relaxed whitespace-pre-wrap break-words shadow-sm ${
          isUser
            ? "bg-blue-600 text-white rounded-br-sm"
            : isError
              ? "bg-red-100 text-red-700 border border-red-300 rounded-bl-sm"
              : "bg-gray-100 text-gray-800 rounded-bl-sm"
        }`}
      >
        {message.content}
      </div>
      <span className="text-xs text-gray-400 mt-1 px-1">
        {formatTime(message.timestamp)}
      </span>
    </div>
  );
}
