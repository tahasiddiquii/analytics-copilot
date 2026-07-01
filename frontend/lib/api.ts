import type { Answer } from "./types";
import { SAMPLE_QUESTIONS } from "./sample";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export async function ask(question: string): Promise<Answer | null> {
  try {
    const res = await fetch(`${API}/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    if (!res.ok) return null;
    return (await res.json()) as Answer;
  } catch {
    return null; // backend offline
  }
}

export async function getQuestions(): Promise<string[]> {
  try {
    const res = await fetch(`${API}/questions`, { cache: "no-store" });
    if (!res.ok) return SAMPLE_QUESTIONS;
    return (await res.json()) as string[];
  } catch {
    return SAMPLE_QUESTIONS;
  }
}

export const API_BASE = API;
