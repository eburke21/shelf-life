import { apiFetch } from "./client";
import type { PersonalLeaderboard, StreakStatus } from "./types";

export async function getStreakStatus(): Promise<StreakStatus> {
  return apiFetch<StreakStatus>("/streaks");
}

export async function getLeaderboard(): Promise<PersonalLeaderboard> {
  return apiFetch<PersonalLeaderboard>("/streaks/leaderboard");
}
