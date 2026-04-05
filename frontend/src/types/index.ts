export interface Message {
  id: string;
  role: "user" | "assistant" | "error";
  content: string;
  timestamp: Date;
}

export interface QueryRequest {
  question: string;
}

export interface QueryResponse {
  answer: string;
  query_time_ms: number;
}

export interface ApiError {
  error: string;
}
