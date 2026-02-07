import { useCallback, useEffect, useState } from "react";
import { getStreakStatus } from "../api/streaks";
import type { StreakStatus } from "../api/types";

export function useStreak() {
  const [streak, setStreak] = useState<StreakStatus | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchStreak = useCallback(async () => {
    try {
      const data = await getStreakStatus();
      setStreak(data);
    } catch {
      // Streak data is non-critical
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchStreak();
  }, [fetchStreak]);

  return { streak, loading, refetch: fetchStreak };
}
