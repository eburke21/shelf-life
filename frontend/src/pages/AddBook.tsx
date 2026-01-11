import {
  Badge,
  Box,
  Button,
  Flex,
  HStack,
  Heading,
  Image,
  Input,
  Skeleton,
  Stack,
  TabsContent,
  TabsList,
  TabsRoot,
  TabsTrigger,
  Text,
} from "@chakra-ui/react";
import { useEffect, useState } from "react";
import { addBook, searchBooks } from "../api/books";
import type { BookSearchResult } from "../api/types";
import { toaster } from "../components/Toaster";
import { useDebounce } from "../hooks/useDebounce";

export default function AddBook() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<BookSearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [addingId, setAddingId] = useState<string | null>(null);
  const debouncedQuery = useDebounce(query, 300);

  useEffect(() => {
    if (!debouncedQuery.trim()) {
      setResults([]);
      return;
    }

    let cancelled = false;
    setLoading(true);

    searchBooks(debouncedQuery)
      .then((data) => {
        if (!cancelled) setResults(data.results);
      })
      .catch(() => {
        if (!cancelled) setResults([]);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [debouncedQuery]);

  const handleAdd = async (result: BookSearchResult) => {
    const key = result.open_library_key ?? result.google_books_id ?? "";
    setAddingId(key);
    try {
      await addBook({
        title: result.title,
        author: result.author,
        cover_url: result.cover_url,
        description: result.description,
        page_count: result.page_count,
        open_library_key: result.open_library_key,
        google_books_id: result.google_books_id,
        tags: result.subjects,
      });
      toaster.create({
        title: "Book added!",
        description: `${result.title} is now on your shelf.`,
        type: "success",
      });
    } catch (err: unknown) {
      const message =
        err instanceof Error && "code" in err && (err as { code: string }).code === "DUPLICATE_BOOK"
          ? "This book is already on your shelf."
          : "Failed to add book.";
      toaster.create({ title: "Error", description: message, type: "error" });
    } finally {
      setAddingId(null);
    }
  };

  return (
    <Box maxW="800px" mx="auto" p={6}>
      <Heading size="xl" mb={6}>
        Add Books
      </Heading>

      <TabsRoot defaultValue="search">
        <TabsList mb={4}>
          <TabsTrigger value="search">Search</TabsTrigger>
          <TabsTrigger value="import">Import</TabsTrigger>
        </TabsList>

        <TabsContent value="search">
          <Input
            placeholder="Search for a book..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            size="lg"
            mb={4}
          />

          {loading && (
            <Stack gap={3}>
              {[1, 2, 3].map((i) => (
                <Skeleton key={i} height="80px" borderRadius="md" />
              ))}
            </Stack>
          )}

          {!loading && !query && (
            <Text color="fg.muted" textAlign="center" py={8}>
              Search for a book to add to your shelf
            </Text>
          )}

          {!loading && query && results.length === 0 && (
            <Text color="fg.muted" textAlign="center" py={8}>
              No results found for &ldquo;{query}&rdquo;
            </Text>
          )}

          {!loading && (
            <Stack gap={3}>
              {results.map((result) => {
                const key =
                  result.open_library_key ??
                  result.google_books_id ??
                  result.title;
                return (
                  <Flex
                    key={key}
                    p={4}
                    borderWidth="1px"
                    borderRadius="md"
                    gap={4}
                    align="flex-start"
                  >
                    {result.cover_url ? (
                      <Image
                        src={result.cover_url}
                        alt={result.title}
                        width="60px"
                        height="80px"
                        objectFit="cover"
                        borderRadius="sm"
                        flexShrink={0}
                      />
                    ) : (
                      <Box
                        width="60px"
                        height="80px"
                        bg="gray.100"
                        borderRadius="sm"
                        flexShrink={0}
                      />
                    )}

                    <Box flex={1} minW={0}>
                      <Text fontWeight="bold" lineClamp={1}>
                        {result.title}
                      </Text>
                      <Text fontSize="sm" color="fg.muted">
                        {result.author}
                        {result.first_publish_year &&
                          ` (${result.first_publish_year})`}
                        {result.page_count && ` \u00B7 ${result.page_count} pages`}
                      </Text>
                      {result.subjects.length > 0 && (
                        <HStack gap={1} mt={1} flexWrap="wrap">
                          {result.subjects.slice(0, 5).map((s) => (
                            <Badge key={s} size="sm" variant="subtle">
                              {s}
                            </Badge>
                          ))}
                        </HStack>
                      )}
                    </Box>

                    <Button
                      size="sm"
                      onClick={() => handleAdd(result)}
                      loading={addingId === key}
                      flexShrink={0}
                    >
                      Add to Shelf
                    </Button>
                  </Flex>
                );
              })}
            </Stack>
          )}
        </TabsContent>

        <TabsContent value="import">
          <Text color="fg.muted" textAlign="center" py={8}>
            CSV import coming in Phase 3
          </Text>
        </TabsContent>
      </TabsRoot>
    </Box>
  );
}
