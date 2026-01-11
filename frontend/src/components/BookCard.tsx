import { Badge, Box, Flex, HStack, Image, Text } from "@chakra-ui/react";
import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import type { Book } from "../api/types";

const STATUS_COLORS: Record<string, string> = {
  want_to_read: "blue",
  reading: "green",
  finished: "purple",
  abandoned: "gray",
};

const STATUS_LABELS: Record<string, string> = {
  want_to_read: "Want to Read",
  reading: "Reading",
  finished: "Finished",
  abandoned: "Abandoned",
};

function PriorityStars({ priority }: { priority: number }) {
  return (
    <HStack gap={0}>
      {[1, 2, 3, 4, 5].map((i) => (
        <Text key={i} fontSize="xs" color={i <= priority ? "amber" : "gray.300"}>
          \u2605
        </Text>
      ))}
    </HStack>
  );
}

export default function BookCard({ book }: { book: Book }) {
  const navigate = useNavigate();

  return (
    <motion.div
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
        bg="white"
        shadow="sm"
        _hover={{ shadow: "md" }}
      >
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
              📖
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
          <HStack mt={2} gap={2}>
            <Badge
              colorPalette={STATUS_COLORS[book.status] ?? "gray"}
              size="sm"
            >
              {STATUS_LABELS[book.status] ?? book.status}
            </Badge>
            <PriorityStars priority={book.user_priority} />
          </HStack>
        </Box>
      </Flex>
    </motion.div>
  );
}
