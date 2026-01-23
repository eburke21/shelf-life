import { apiFetch } from "./client";
import type { MoodCheckInResponse, MoodLogResponse } from "./types";

export async function submitMood(
  emoji: string,
  text?: string,
): Promise<MoodCheckInResponse> {
  return apiFetch<MoodCheckInResponse>("/mood", {
    method: "POST",
    body: { emoji, text: text || null },
  });
}

export async function getLatestMood(): Promise<MoodLogResponse | null> {
  return apiFetch<MoodLogResponse | null>("/mood/latest");
}

export async function getMoodHistory(
  limit = 14,
): Promise<MoodLogResponse[]> {
  return apiFetch<MoodLogResponse[]>(`/mood/history?limit=${limit}`);
}
