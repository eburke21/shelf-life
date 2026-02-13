import {
  Badge,
  Box,
  Flex,
  Grid,
  HStack,
  Heading,
  Skeleton,
  Stack,
  Text,
} from "@chakra-ui/react";
import { useEffect, useState } from "react";
import { getLeaderboard } from "../api/streaks";
import type { LeaderboardRecord } from "../api/types";
import { useStreak } from "../hooks/useStreak";

const MILESTONE_EMOJIS: Record<string, string> = {
  streak_3: "🌱",
  streak_7: "⚔️",
  streak_14: "🎯",
  streak_30: "👑",
  streak_100: "💯",
  books_5: "📚",
  books_10: "🔟",
  books_25: "🐛",
  genre_explorer: "🧭",
};

const ALL_MILESTONES = [
  { type: "streak_3", label: "Getting Started", target: 3 },
  { type: "streak_7", label: "Week Warrior", target: 7 },
  { type: "streak_14", label: "Fortnight Focus", target: 14 },
  { type: "streak_30", label: "Monthly Master", target: 30 },
  { type: "streak_100", label: "Century Reader", target: 100 },
  { type: "books_5", label: "Shelf Starter", target: 5 },
  { type: "books_10", label: "Double Digits", target: 10 },
  { type: "books_25", label: "Bookworm", target: 25 },
  { type: "genre_explorer", label: "Genre Explorer", target: 5 },
];

const RECORD_UNITS: Record<string, string> = {
  "Longest Streak": "days",
  "Most Books in a Month": "books",
  "Most Diverse Month": "genres",
  "Fastest Read": "days",
};

export default function StreakCenter() {
  const { streak, loading } = useStreak();
  const [leaderboard, setLeaderboard] = useState<LeaderboardRecord[]>([]);

  useEffect(() => {
    getLeaderboard()
      .then((data) => setLeaderboard(data.records))
      .catch(() => {});
  }, []);

  if (loading || !streak) {
    return (
      <Box maxW="800px" mx="auto" p={6}>
        <Skeleton height="32px" width="120px" mb={4} />
        <Skeleton height="180px" borderRadius="xl" mb={6} />
        <Skeleton height="24px" width="120px" mb={4} />
        <Grid templateColumns={{ base: "repeat(2, 1fr)", md: "repeat(3, 1fr)" }} gap={3} mb={6}>
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <Skeleton key={i} height="100px" borderRadius="lg" />
          ))}
        </Grid>
        <Skeleton height="24px" width="120px" mb={4} />
        <Flex gap={4} flexWrap="wrap">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} flex={1} minW="140px" height="80px" borderRadius="lg" />
          ))}
        </Flex>
      </Box>
    );
  }

  const achievedTypes = new Set(streak.milestones.map((m) => m.milestone_type));

  return (
    <Box maxW="800px" mx="auto" p={6}>
      {/* Hero */}
      <Flex
        direction="column"
        align="center"
        p={8}
        mb={6}
        borderWidth="1px"
        borderRadius="xl"
        bg="orange.50"
      >
        <Text fontSize="5xl" mb={2}>
          {"🔥"}
        </Text>
        <HStack gap={2} align="baseline">
          <Heading size="3xl">{streak.current_streak}</Heading>
          <Text fontSize="lg" color="fg.muted">
            day streak
          </Text>
        </HStack>
        <Text fontSize="sm" color="fg.muted" mt={1}>
          Longest: {streak.longest_streak} days
        </Text>
        <HStack gap={4} mt={3}>
          <Badge size="sm" variant="subtle" colorPalette="orange">
            {streak.total_check_ins} check-ins
          </Badge>
          <Badge size="sm" variant="subtle" colorPalette="blue">
            {streak.total_books_finished} books finished
          </Badge>
        </HStack>
      </Flex>

      {/* Milestones Grid */}
      <Box mb={6}>
        <Heading size="md" mb={4}>
          Milestones
        </Heading>
        <Grid templateColumns={{ base: "repeat(2, 1fr)", md: "repeat(3, 1fr)" }} gap={3}>
          {ALL_MILESTONES.map((m) => {
            const achieved = achievedTypes.has(m.type);
            const achievedData = streak.milestones.find(
              (ms) => ms.milestone_type === m.type,
            );
            return (
              <Flex
                key={m.type}
                direction="column"
                align="center"
                p={4}
                borderWidth="1px"
                borderRadius="lg"
                bg={achieved ? "white" : "gray.50"}
                opacity={achieved ? 1 : 0.5}
                textAlign="center"
              >
                <Text fontSize="2xl" mb={1}>
                  {MILESTONE_EMOJIS[m.type] ?? "🏆"}
                </Text>
                <Text fontWeight="semibold" fontSize="sm">
                  {m.label}
                </Text>
                {achieved && achievedData ? (
                  <Text fontSize="xs" color="fg.muted">
                    {new Date(achievedData.achieved_at).toLocaleDateString()}
                  </Text>
                ) : (
                  <Text fontSize="xs" color="fg.muted">
                    Target: {m.target}
                  </Text>
                )}
              </Flex>
            );
          })}
        </Grid>
      </Box>

      {/* Reading Pace */}
      <Box mb={6}>
        <Heading size="md" mb={4}>
          Reading Pace
        </Heading>
        <Flex gap={4} flexWrap="wrap">
          <Box
            flex={1}
            minW="140px"
            p={4}
            borderWidth="1px"
            borderRadius="lg"
            textAlign="center"
          >
            <Text fontSize="2xl" fontWeight="bold">
              {streak.reading_pace.books_per_month}
            </Text>
            <Text fontSize="xs" color="fg.muted">
              books/month
            </Text>
          </Box>
          <Box
            flex={1}
            minW="140px"
            p={4}
            borderWidth="1px"
            borderRadius="lg"
            textAlign="center"
          >
            <Text fontSize="2xl" fontWeight="bold">
              {streak.reading_pace.avg_days_per_book ?? "—"}
            </Text>
            <Text fontSize="xs" color="fg.muted">
              avg days/book
            </Text>
          </Box>
          <Box
            flex={1}
            minW="140px"
            p={4}
            borderWidth="1px"
            borderRadius="lg"
            textAlign="center"
          >
            <Text fontSize="2xl" fontWeight="bold">
              {streak.reading_pace.current_book_days ?? "—"}
            </Text>
            <Text fontSize="xs" color="fg.muted">
              days on current book
            </Text>
          </Box>
        </Flex>
      </Box>

      {/* Personal Leaderboard */}
      {leaderboard.length > 0 && (
        <Box>
          <Heading size="md" mb={4}>
            Personal Bests
          </Heading>
          <Stack gap={3}>
            {leaderboard.map((record) => (
              <Flex
                key={record.category}
                p={4}
                borderWidth="1px"
                borderRadius="lg"
                justify="space-between"
                align="center"
              >
                <Box>
                  <Text fontWeight="semibold" fontSize="sm">
                    {record.category}
                  </Text>
                  {record.book_title && (
                    <Text fontSize="xs" color="fg.muted">
                      {record.book_title}
                    </Text>
                  )}
                  {record.achieved_date && (
                    <Text fontSize="xs" color="fg.muted">
                      {new Date(record.achieved_date).toLocaleDateString()}
                    </Text>
                  )}
                </Box>
                <HStack gap={1}>
                  <Text fontWeight="bold" fontSize="lg">
                    {record.value}
                  </Text>
                  <Text fontSize="xs" color="fg.muted">
                    {RECORD_UNITS[record.category] ?? ""}
                  </Text>
                </HStack>
              </Flex>
            ))}
          </Stack>
        </Box>
      )}
    </Box>
  );
}
