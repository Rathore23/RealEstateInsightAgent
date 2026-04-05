import { QueryResponse } from "../types";

const API_URL = import.meta.env.VITE_API_URL as string;
const API_KEY = import.meta.env.VITE_API_KEY as string;

export class ApiException extends Error {
  constructor(
    public readonly statusCode: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiException";
  }
}

export async function sendQuery(question: string): Promise<QueryResponse> {
  const response = await fetch(`${API_URL}/api/query`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": API_KEY,
    },
    body: JSON.stringify({ question }),
  });

  if (!response.ok) {
    let errorMessage = "An unexpected error occurred.";
    try {
      const body = await response.json();
      // FastAPI wraps HTTPException detail in { detail: ... }
      const detail = body?.detail ?? body;
      errorMessage =
        typeof detail === "string"
          ? detail
          : (detail?.error ?? JSON.stringify(detail));
    } catch {
      // ignore JSON parse failure
    }

    if (response.status === 401) {
      throw new ApiException(401, "Authentication error. Check your API key.");
    }
    if (response.status === 429) {
      throw new ApiException(429, "Rate limit reached, please wait.");
    }
    if (response.status === 400) {
      throw new ApiException(400, errorMessage);
    }
    throw new ApiException(response.status, errorMessage);
  }

  return response.json() as Promise<QueryResponse>;
}
