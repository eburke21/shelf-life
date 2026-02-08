import {
  Box,
  Button,
  Flex,
  HStack,
  Heading,
  Skeleton,
  Stack,
  TabsContent,
  TabsList,
  TabsRoot,
  TabsTrigger,
  Text,
} from "@chakra-ui/react";
import { AnimatePresence, LayoutGroup } from "framer-motion";
import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { seedLibrary } from "../api/books";
import type { MilestoneInfo, MoodCheckInResponse } from "../api/types";
import BookCard from "../components/BookCard";
import MilestoneCelebration from "../components/MilestoneCelebration";
import MoodCheckIn from "../components/MoodCheckIn";
import StreakWidget from "../components/StreakWidget";
import { toaster } from "../components/Toaster";
import { useMood } from "../hooks/useMood";
import { useShelf } from "../hooks/useShelf";
import { useStreak } from "../hooks/useStreak";

const STATUS_TABS = [
  { value: "all", label: "All" },
  { value: "want_to_read", label: "Want to Read" },
  { value: "reading", label: "Reading" },
  { value: "finished", label: "Finished" },
];

const GETTING_STARTED_STEPS = [
  {
    icon: "1",
    title: "Add books to your shelf",
    description: "Search by title or import your Goodreads library",
  },
  {
    icon: "2",
    title: "Check in with your mood",
    description: "Tell us how you're feeling with a quick emoji tap",
  },
  {
    icon: "3",
    title: "Get personalized rankings",
    description: "Your shelf reorders based on what fits your mood right now",
  },
];

function formatMoodTime(isoString: string): string {
  const date = new Date(isoString);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60_000);
  if (diffMins < 1) return "just now";
  if (diffMins < 60) return `${diffMins}m ago`;
  const diffHours = Math.floor(diffMins / 60);
  if (diffHours < 24) return `${diffHours}h ago`;
  const diffDays = Math.floor(diffHours / 24);
  return `${diffDays}d ago`;
}

function EmptyShelf({ onSeed }: { onSeed: () => void }) {
  const navigate = useNavigate();
  const [seeding, setSeeding] = useState(false);

  const handleSeed = async () => {
    setSeeding(true);
    try {
      const result = await seedLibrary();
      toaster.create({
        title: `Added ${result.added} books`,
        description: "Your sample library is ready to explore",
        type: "success",
      });
      onSeed();
    } catch {
      toaster.create({
        title: "Failed to seed library",
        type: "error",
      });
    } finally {
      setSeeding(false);
    }
  };

  return (
    <Box py={8}>
      <Stack gap={8} textAlign="center">
        {/* Hero */}
        <Box>
          <Text fontSize="4xl" mb={2}>
            {"📚"}
          </Text>
          <Heading size="lg" mb={2}>
            Welcome to ShelfLife
          </Heading>
          <Text color="fg.muted" maxW="400px" mx="auto">
            Your personal reading companion that learns your mood and surfaces
            the right book at the right time.
          </Text>
        </Box>

        {/* How it works */}
        <Stack gap={4} maxW="500px" mx="auto" w="full">
          {GETTING_STARTED_STEPS.map((step) => (
            <Flex
              key={step.icon}
              gap={4}
              align="flex-start"
              textAlign="left"
              p={4}
              borderWidth="1px"
              borderRadius="lg"
            >
              <Flex
                w="32px"
                h="32px"
                borderRadius="full"
                bg="navy"
                color="white"
                align="center"
                justify="center"
                fontSize="sm"
                fontWeight="bold"
                flexShrink={0}
              >
                {step.icon}
              </Flex>
              <Box>
                <Text fontWeight="semibold" fontSize="sm">
                  {step.title}
                </Text>
                <Text fontSize="sm" color="fg.muted">
                  {step.description}
                </Text>
              </Box>
            </Flex>
          ))}
        </Stack>

        {/* Actions */}
        <HStack gap={3} justify="center">
          <Button onClick={() => navigate("/add")} size="lg">
            Search for Books
          </Button>
          <Button
            onClick={() => navigate("/add")}
            variant="outline"
            size="lg"
          >
            Import from Goodreads
          </Button>
          <Button
            onClick={handleSeed}
            variant="outline"
            size="lg"
            loading={seeding}
            loadingText="Seeding..."
          >
            Seed Sample Library
          </Button>
        </HStack>
      </Stack>
    </Box>
  );
}

export default function Dashboard() {
  const [statusFilter, setStatusFilter] = useState<string | undefined>(
    undefined,
  );
  const [ranked, setRanked] = useState(false);
  const { books, total, loading, error, refetch } = useShelf(
    statusFilter,
    ranked,
  );
  const { latest, history, refetch: refetchMood } = useMood();
  const { streak, refetch: refetchStreak } = useStreak();
  const navigate = useNavigate();
  const [celebratingMilestone, setCelebratingMilestone] =
    useState<MilestoneInfo | null>(null);

  // Enable ranked mode when a mood exists
  useEffect(() => {
    if (latest) setRanked(true);
  }, [latest]);

  const handleTabChange = (details: { value: string }) => {
    setStatusFilter(details.value === "all" ? undefined : details.value);
  };

  const handleMoodSubmit = useCallback(
    (response: MoodCheckInResponse) => {
      refetchMood();
      refetchStreak();
      setRanked(true);

      // Trigger milestone celebration if any
      if (response.new_milestones && response.new_milestones.length > 0) {
        setCelebratingMilestone(response.new_milestones[0]);
      }
    },
    [refetchMood, refetchStreak],
  );

  const handleDismissCelebration = useCallback(() => {
    setCelebratingMilestone(null);
  }, []);

  // True empty state — no books at all, not just a filtered view
  const isFirstVisit = !loading && !error && total === 0 && !statusFilter;

  return (
    <Box maxW="800px" mx="auto" p={6}>
      <MilestoneCelebration
        milestone={celebratingMilestone}
        onDismiss={handleDismissCelebration}
      />

      {!isFirstVisit && <MoodCheckIn onMoodSubmit={handleMoodSubmit} />}

      {/* Streak widget */}
      {!isFirstVisit && streak && streak.current_streak > 0 && (
        <StreakWidget streak={streak} />
      )}

      {/* Streak at risk banner */}
      {!isFirstVisit && streak && streak.current_streak > 0 && streak.last_active_date && (() => {
        const lastActive = new Date(streak.last_active_date + "T00:00:00");
        const today = new Date();
        today.setHours(0, 0, 0, 0);
        const diffDays = Math.floor(
          (today.getTime() - lastActive.getTime()) / 86_400_000,
        );
        // Show warning if last active was yesterday (at risk of losing streak tomorrow)
        if (diffDays === 1) {
          return (
            <Box
              p={3}
              mb={4}
              borderRadius="md"
              bg="orange.50"
              borderWidth="1px"
              borderColor="orange.200"
            >
              <Text fontSize="sm" color="orange.700" textAlign="center">
                {"⚠️"} Don&apos;t lose your {streak.current_streak}-day streak!
                Check in today to keep it going.
              </Text>
            </Box>
          );
        }
        return null;
      })()}

      {/* Current mood state */}
      {!isFirstVisit && latest && (
        <Flex
          align="center"
          gap={2}
          mb={4}
          p={2}
          borderRadius="md"
          bg="gray.50"
        >
          <Text fontSize="lg">{latest.emoji}</Text>
          <Text fontSize="sm" color="fg.muted" flex={1}>
            {latest.summary ?? "Mood logged"}
          </Text>
          <Text fontSize="xs" color="fg.muted">
            {formatMoodTime(latest.created_at)}
          </Text>
        </Flex>
      )}

      {/* Recent mood history — last 7 emojis */}
      {!isFirstVisit && history.length > 1 && (
        <HStack gap={1} mb={4} justify="center">
          <Text fontSize="xs" color="fg.muted" mr={1}>
            Recent:
          </Text>
          {history.map((log) => (
            <Text key={log.id} fontSize="md" title={log.created_at}>
              {log.emoji}
            </Text>
          ))}
        </HStack>
      )}

      {!isFirstVisit && !latest && (
        <Box
          p={3}
          mb={4}
          borderRadius="md"
          bg="blue.50"
          textAlign="center"
        >
          <Text fontSize="sm" color="blue.700">
            Check in to get personalized rankings
          </Text>
        </Box>
      )}

      <Flex justify="space-between" align="center" mb={6}>
        <Heading size="xl">Your Shelf</Heading>
        {!isFirstVisit && (
          <HStack gap={2}>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => navigate("/streaks")}
            >
              Streaks
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => navigate("/settings")}
            >
              Settings
            </Button>
            <Button onClick={() => navigate("/add")}>Add Books</Button>
          </HStack>
        )}
      </Flex>

      {isFirstVisit ? (
        <EmptyShelf onSeed={refetch} />
      ) : (
        <TabsRoot defaultValue="all" onValueChange={handleTabChange}>
          <TabsList mb={4}>
            {STATUS_TABS.map((tab) => (
              <TabsTrigger key={tab.value} value={tab.value}>
                {tab.label}
              </TabsTrigger>
            ))}
          </TabsList>

          {STATUS_TABS.map((tab) => (
            <TabsContent key={tab.value} value={tab.value}>
              {loading && (
                <Stack gap={3}>
                  {[1, 2, 3].map((i) => (
                    <Skeleton key={i} height="100px" borderRadius="lg" />
                  ))}
                </Stack>
              )}

              {error && (
                <Text color="red.500" textAlign="center" py={8}>
                  {error}
                </Text>
              )}

              {!loading && !error && books.length === 0 && (
                <Box textAlign="center" py={8}>
                  <Text color="fg.muted">
                    No books with this status yet.
                  </Text>
                </Box>
              )}

              {!loading && !error && (
                <LayoutGroup>
                  <AnimatePresence mode="popLayout">
                    <Stack gap={3}>
                      {books.map((book) => (
                        <BookCard key={book.id} book={book} />
                      ))}
                    </Stack>
                  </AnimatePresence>
                </LayoutGroup>
              )}
            </TabsContent>
          ))}
        </TabsRoot>
      )}
    </Box>
  );
}
