import type { ChatAnswer, WorkingMemory } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function extractDetail(res: Response): Promise<string> {
  try {
    const data = await res.json();
    return typeof data.detail === "string" ? data.detail : res.statusText;
  } catch {
    return res.statusText;
  }
}

export async function analyzePaper(file: File): Promise<WorkingMemory> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${API_BASE}/analyze`, { method: "POST", body: formData });
  if (!res.ok) throw new ApiError(res.status, await extractDetail(res));
  return res.json();
}

export async function askQuestion(paperId: string, question: string): Promise<ChatAnswer> {
  const res = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ paper_id: paperId, question }),
  });
  if (!res.ok) throw new ApiError(res.status, await extractDetail(res));
  return res.json();
}

export function pdfUrl(paperId: string): string {
  return `${API_BASE}/report/${paperId}/pdf`;
}
