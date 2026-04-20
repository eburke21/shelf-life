import { Badge, Box, Flex, HStack, Image, Text } from "@chakra-ui/react";
import { AnimatePresence, motion } from "framer-motion";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { refreshExplanations } from "../api/books";
import type { BookStatus, RankedBook } from "../api/types";
import { STATUS_META } from "../utils/displayConstants";

interface BookCardProps {
  book: RankedBook;
  // Lifted state setter from useShelf — keeps the hook as the single source
  // of truth so a parent refetch can't surface a stale local explanation.
  onExplanationGenerated?: (bookId: string, explanation: string) => void;
}

const RANK_STYLES: Record<number, { bg: string; color: string }> = {
  1: { bg: "yellow.400", color: "yellow.900" },
  2: { bg: "gray.300", color: "gray.700" },
  3: { bg: "orange.300", color: "orange.800" },
};

function RankBadge({ rank }: { rank: number }) {
  const style = RANK_STYLES[rank] ?? { bg: "gray.100", color: "gray.600" };
  return (
    <Flex
      w="28px"
      h="28px"
      borderRadius="full"
      bg={style.bg}
      color={style.color}
      align="center"
      justify="center"
      fontSize="xs"
      fontWeight="bold"
      flexShrink={0}
    >
      {rank}
    </Flex>
  );
}

function PriorityStars({ priority }: { priority: number }) {
  return (
    <HStack gap={0}>
      {[1, 2, 3, 4, 5].map((i) => (
        <Text
          key={i}
          fontSize="xs"
          color={i <= priority ? "amber" : "gray.300"}
        >
          {"\u2605"}
        </Text>
      ))}
    </HStack>
  );
}

export default function BookCard({ book, onExplanationGenerated }: BookCardProps) {
  const navigate = useNavigate();
  const [generating, setGenerating] = useState(false);

  // book.explanation is the single source of truth (state lives in useShelf).
  const explanation = book.explanation;

  const handleGenerateExplanation = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (generating) return;
    setGenerating(true);
    try {
      const result = await refreshExplanations([book.id]);
      if (result.explanations.length > 0 && onExplanationGenerated) {
        onExplanationGenerated(book.id, result.explanations[0].explanation);
      }
    } catch {
      // Silently fail — user can try again
    } finally {
      setGenerating(false);
    }
  };

  return (
    <motion.div
      layout
      whileHover={{ y: -2 }}
      transition={{ duration: 0.15 }}
      style={{ cursor: "pointer" }}
      onClick={() => navigate(`/book/${book.id}`)}
    >
      <Flex
        p={4}
        borderWidth="1px"
        borderRadius="lg"
        gap={4}
        align="flex-start"
        bg="surface.card"
        shadow="sm"
        _hover={{ shadow: "md" }}
      >
        {book.rank != null && <RankBadge rank={book.rank} />}

        {book.cover_url ? (
          <Image
            src={book.cover_url}
            alt={book.title}
            width="60px"
            height="85px"
            objectFit="cover"
            borderRadius="sm"
            flexShrink={0}
            loading="lazy"
          />
        ) : (
          <Flex
            width="60px"
            height="85px"
            bg="gray.100"
            borderRadius="sm"
            flexShrink={0}
            align="center"
            justify="center"
          >
            <Text fontSize="2xl" color="gray.400">
              {"📖"}
            </Text>
          </Flex>
        )}

        <Box flex={1} minW={0}>
          <Text fontWeight="bold" lineClamp={1}>
            {book.title}
          </Text>
          <Text fontSize="sm" color="fg.muted">
            {book.author}
          </Text>

          {/* Explanation */}
          {book.rank != null && (
            <AnimatePresence mode="wait">
              {explanation ? (
                <motion.div
                  key="explanation"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ duration: 0.3 }}
                >
                  <Text
                    fontSize="xs"
                    fontStyle="italic"
                    color="fg.muted"
                    mt={1}
                    lineClamp={2}
                  >
                    {explanation}
                  </Text>
                </motion.div>
              ) : (
                <Text
                  fontSize="xs"
                  color="blue.500"
                  mt={1}
                  cursor="pointer"
                  _hover={{ textDecoration: "underline" }}
                  onClick={handleGenerateExplanation}
                >
                  {generating ? "Generating..." : "Generate explanation"}
                </Text>
              )}
            </AnimatePresence>
          )}

          <HStack mt={2} gap={2}>
            <Badge
              colorPalette={STATUS_META[book.status as BookStatus]?.color ?? "gray"}
              size="sm"
            >
              {STATUS_META[book.status as BookStatus]?.label ?? book.status}
            </Badge>
            <PriorityStars priority={book.user_priority} />
            {book.top_factor && (
              <Badge size="sm" variant="subtle" colorPalette="blue">
                {book.top_factor}
              </Badge>
            )}
          </HStack>
          {book.final_score != null && (
            <Box
              mt={1}
              h="4px"
              bg="gray.100"
              borderRadius="full"
              overflow="hidden"
            >
              <Box
                h="full"
                bg="navy"
                borderRadius="full"
                style={{ width: `${Math.round(book.final_score * 100)}%` }}
              />
            </Box>
          )}
        </Box>
      </Flex>
    </motion.div>
  );
}
