import { apiFetch } from "./client";
import type { RankingConfig } from "./types";

export async function getRankingConfig(): Promise<RankingConfig> {
  return apiFetch<RankingConfig>("/ranking/config");
}

export async function updateRankingConfig(
  config: Partial<RankingConfig>,
): Promise<RankingConfig> {
  return apiFetch<RankingConfig>("/ranking/config", {
    method: "PUT",
    body: config,
  });
}
