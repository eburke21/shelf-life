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
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import BookCard from "../components/BookCard";
import MoodCheckIn from "../components/MoodCheckIn";
import { useMood } from "../hooks/useMood";
import { useShelf } from "../hooks/useShelf";

const STATUS_TABS = [
  { value: "all", label: "All" },
  { value: "want_to_read", label: "Want to Read" },
  { value: "reading", label: "Reading" },
  { value: "finished", label: "Finished" },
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

export default function Dashboard() {
  const [statusFilter, setStatusFilter] = useState<string | undefined>(
    undefined,
  );
  const { books, loading, error } = useShelf(statusFilter);
  const { latest, history, refetch: refetchMood } = useMood();
  const navigate = useNavigate();

  const handleTabChange = (details: { value: string }) => {
    setStatusFilter(details.value === "all" ? undefined : details.value);
  };

  return (
    <Box maxW="800px" mx="auto" p={6}>
      <MoodCheckIn
        onMoodSubmit={() => {
          refetchMood();
        }}
      />

      {/* Current mood state */}
      {latest && (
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
      {history.length > 1 && (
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

      {!latest && (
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
        <Button onClick={() => navigate("/add")}>Add Books</Button>
      </Flex>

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
              <Box textAlign="center" py={12}>
                <Text color="fg.muted" mb={4}>
                  No books yet. Start building your shelf!
                </Text>
                <Button onClick={() => navigate("/add")}>
                  Search for Books
                </Button>
              </Box>
            )}

            {!loading && !error && (
              <Stack gap={3}>
                {books.map((book) => (
                  <BookCard key={book.id} book={book} />
                ))}
              </Stack>
            )}
          </TabsContent>
        ))}
      </TabsRoot>
    </Box>
  );
}
