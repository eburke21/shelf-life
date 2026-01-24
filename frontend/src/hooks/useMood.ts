import { useCallback, useEffect, useState } from "react";
import { getLatestMood, getMoodHistory } from "../api/mood";
import type { MoodLogResponse } from "../api/types";

export function useMood() {
  const [latest, setLatest] = useState<MoodLogResponse | null>(null);
  const [history, setHistory] = useState<MoodLogResponse[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchMood = useCallback(async () => {
    setLoading(true);
    try {
      const [latestData, historyData] = await Promise.all([
        getLatestMood(),
        getMoodHistory(7),
      ]);
      setLatest(latestData);
      setHistory(historyData);
    } catch {
      // Silently fail — mood is supplementary
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchMood();
  }, [fetchMood]);

  return { latest, history, loading, refetch: fetchMood };
}
