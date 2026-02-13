import {
  Badge,
  Box,
  Button,
  Flex,
  HStack,
  Heading,
  Image,
  Skeleton,
  Stack,
  Text,
} from "@chakra-ui/react";
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  deleteBook,
  getBook,
  getShelf,
  refreshExplanations,
  updateBook,
} from "../api/books";
import type { Book, BookStatus, MilestoneInfo, RankedBook } from "../api/types";
import MilestoneCelebration from "../components/MilestoneCelebration";
import ScoreBreakdown from "../components/ScoreBreakdown";
import { toaster } from "../components/Toaster";

const STATUS_OPTIONS: { value: BookStatus; label: string }[] = [
  { value: "want_to_read", label: "Want to Read" },
  { value: "reading", label: "Reading" },
  { value: "finished", label: "Finished" },
  { value: "abandoned", label: "Abandoned" },
];

export default function BookDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [book, setBook] = useState<Book | null>(null);
  const [loading, setLoading] = useState(true);
  const [updating, setUpdating] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [rankedData, setRankedData] = useState<RankedBook | null>(null);
  const [explanation, setExplanation] = useState<string | null>(null);
  const [refreshingExplanation, setRefreshingExplanation] = useState(false);
  const [celebratingMilestone, setCelebratingMilestone] =
    useState<MilestoneInfo | null>(null);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    getBook(id)
      .then(setBook)
      .catch(() => setBook(null))
      .finally(() => setLoading(false));

    getShelf(undefined, true)
      .then((data) => {
        const match = data.books.find((b) => b.id === id);
        if (match && "weighted_breakdown" in match && match.weighted_breakdown) {
          const ranked = match as RankedBook;
          setRankedData(ranked);
          if (ranked.explanation) {
            setExplanation(ranked.explanation);
          }
        }
      })
      .catch(() => {});
  }, [id]);

  const handleStatusChange = async (newStatus: BookStatus) => {
    if (!id || !book || newStatus === book.status) return;
    setUpdating(true);
    try {
      const result = await updateBook(id, { status: newStatus });
      setBook(result);
      toaster.create({
        title: "Status updated",
        type: "success",
      });
      // Trigger milestone celebration if any
      if (result.new_milestones && result.new_milestones.length > 0) {
        setCelebratingMilestone(result.new_milestones[0]);
      }
    } catch {
      toaster.create({ title: "Failed to update status", type: "error" });
    } finally {
      setUpdating(false);
    }
  };

  const handlePriorityChange = async (priority: number) => {
    if (!id || !book || priority === book.user_priority) return;
    setUpdating(true);
    try {
      const updated = await updateBook(id, { user_priority: priority });
      setBook(updated);
      toaster.create({ title: "Priority updated", type: "success" });
    } catch {
      toaster.create({ title: "Failed to update priority", type: "error" });
    } finally {
      setUpdating(false);
    }
  };

  const handleDelete = async () => {
    if (!id) return;
    try {
      await deleteBook(id);
      toaster.create({ title: "Book deleted", type: "success" });
      navigate("/");
    } catch {
      toaster.create({ title: "Failed to delete book", type: "error" });
    }
  };

  const handleRefreshExplanation = async () => {
    if (!id || refreshingExplanation) return;
    setRefreshingExplanation(true);
    try {
      const result = await refreshExplanations([id]);
      if (result.explanations.length > 0) {
        setExplanation(result.explanations[0].explanation);
      }
    } catch {
      toaster.create({ title: "Failed to generate explanation", type: "error" });
    } finally {
      setRefreshingExplanation(false);
    }
  };

  if (loading) {
    return (
      <Box maxW="800px" mx="auto" p={6}>
        <Skeleton height="32px" width="120px" mb={4} />
        <Flex gap={6} direction={{ base: "column", md: "row" }}>
          <Skeleton width="180px" height="260px" borderRadius="md" flexShrink={0} />
          <Stack gap={4} flex={1}>
            <Skeleton height="28px" width="60%" />
            <Skeleton height="20px" width="40%" />
            <Skeleton height="80px" />
            <Skeleton height="36px" width="80%" />
            <Skeleton height="36px" width="60%" />
          </Stack>
        </Flex>
      </Box>
    );
  }

  if (!book) {
    return (
      <Box maxW="800px" mx="auto" p={6}>
        <Text>Book not found.</Text>
        <Button mt={4} onClick={() => navigate("/")}>
          Back to Shelf
        </Button>
      </Box>
    );
  }

  return (
    <Box maxW="800px" mx="auto" p={6}>
      <MilestoneCelebration
        milestone={celebratingMilestone}
        onDismiss={() => setCelebratingMilestone(null)}
      />

      <Button variant="ghost" mb={4} onClick={() => navigate("/")}>
        &larr; Back to Shelf
      </Button>

      <Flex gap={6} direction={{ base: "column", md: "row" }}>
        {/* Cover */}
        {book.cover_url ? (
          <Image
            src={book.cover_url}
            alt={book.title}
            width="180px"
            height="260px"
            objectFit="cover"
            borderRadius="md"
            flexShrink={0}
          />
        ) : (
          <Flex
            width="180px"
            height="260px"
            bg="gray.100"
            borderRadius="md"
            flexShrink={0}
            align="center"
            justify="center"
          >
            <Text fontSize="4xl">📖</Text>
          </Flex>
        )}

        {/* Details */}
        <Stack gap={4} flex={1}>
          <Box>
            <Heading size="lg">{book.title}</Heading>
            <Text fontSize="lg" color="fg.muted">
              {book.author}
            </Text>
            {book.page_count && (
              <Text fontSize="sm" color="fg.muted">
                {book.page_count} pages
              </Text>
            )}
          </Box>

          {book.description && (
            <Text fontSize="sm" lineClamp={6}>
              {book.description}
            </Text>
          )}

          {/* Tags */}
          {book.tags.length > 0 && (
            <HStack gap={1} flexWrap="wrap">
              {book.tags.map((tag) => (
                <Badge key={tag} size="sm" variant="subtle">
                  {tag}
                </Badge>
              ))}
            </HStack>
          )}

          {/* Status */}
          <Box>
            <Text fontWeight="semibold" mb={2}>
              Status
            </Text>
            <HStack gap={2} flexWrap="wrap">
              {STATUS_OPTIONS.map((opt) => (
                <Button
                  key={opt.value}
                  size="sm"
                  variant={book.status === opt.value ? "solid" : "outline"}
                  onClick={() => handleStatusChange(opt.value)}
                  disabled={updating}
                >
                  {opt.label}
                </Button>
              ))}
            </HStack>
          </Box>

          {/* Priority */}
          <Box>
            <Text fontWeight="semibold" mb={2}>
              Priority
            </Text>
            <HStack gap={1}>
              {[1, 2, 3, 4, 5].map((i) => (
                <Button
                  key={i}
                  size="sm"
                  variant="ghost"
                  onClick={() => handlePriorityChange(i)}
                  disabled={updating}
                  style={{
                    color: i <= book.user_priority ? "#D4A574" : "#ccc",
                    fontSize: "1.25rem",
                    minWidth: "auto",
                    padding: "0 2px",
                  }}
                >
                  ★
                </Button>
              ))}
            </HStack>
          </Box>

          {/* Explanation */}
          {rankedData && (
            <Box p={4} borderWidth="1px" borderRadius="md" bg="blue.50">
              <Flex justify="space-between" align="center" mb={explanation ? 2 : 0}>
                <Text fontWeight="semibold" fontSize="sm">
                  Why read this now?
                </Text>
                <Button
                  size="xs"
                  variant="ghost"
                  onClick={handleRefreshExplanation}
                  disabled={refreshingExplanation}
                >
                  {refreshingExplanation ? "Generating..." : explanation ? "Refresh" : "Generate"}
                </Button>
              </Flex>
              {explanation && (
                <Text fontSize="sm" fontStyle="italic" color="fg.muted">
                  {explanation}
                </Text>
              )}
            </Box>
          )}

          {/* Score breakdown */}
          {rankedData?.weighted_breakdown &&
          rankedData?.final_score != null ? (
            <Box p={4} borderWidth="1px" borderRadius="md">
              <ScoreBreakdown
                breakdown={rankedData.weighted_breakdown}
                finalScore={rankedData.final_score}
              />
            </Box>
          ) : (
            <Box
              p={4}
              borderWidth="1px"
              borderRadius="md"
              borderStyle="dashed"
            >
              <Text color="fg.muted" fontSize="sm">
                Check in with your mood to see score breakdown
              </Text>
            </Box>
          )}

          {/* Delete */}
          <Box pt={4} borderTopWidth="1px">
            {!confirmDelete ? (
              <Button
                variant="outline"
                colorPalette="red"
                size="sm"
                onClick={() => setConfirmDelete(true)}
              >
                Delete Book
              </Button>
            ) : (
              <HStack gap={2}>
                <Text fontSize="sm" color="red.500">
                  Are you sure?
                </Text>
                <Button
                  colorPalette="red"
                  size="sm"
                  onClick={handleDelete}
                >
                  Yes, Delete
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setConfirmDelete(false)}
                >
                  Cancel
                </Button>
              </HStack>
            )}
          </Box>
        </Stack>
      </Flex>
    </Box>
  );
}
