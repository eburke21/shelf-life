import {
  Box,
  Button,
  Flex,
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
import { useShelf } from "../hooks/useShelf";

const STATUS_TABS = [
  { value: "all", label: "All" },
  { value: "want_to_read", label: "Want to Read" },
  { value: "reading", label: "Reading" },
  { value: "finished", label: "Finished" },
];

export default function Dashboard() {
  const [statusFilter, setStatusFilter] = useState<string | undefined>(
    undefined,
  );
  const { books, loading, error } = useShelf(statusFilter);
  const navigate = useNavigate();

  const handleTabChange = (details: { value: string }) => {
    setStatusFilter(details.value === "all" ? undefined : details.value);
  };

  return (
    <Box maxW="800px" mx="auto" p={6}>
      {/* Placeholder for mood check-in banner (Phase 4) */}
      <Box
        p={4}
        mb={6}
        borderWidth="1px"
        borderRadius="lg"
        borderStyle="dashed"
        textAlign="center"
      >
        <Text color="fg.muted">Mood check-in coming in Phase 4</Text>
      </Box>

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
