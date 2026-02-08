import { Box, Flex, Heading, Text } from "@chakra-ui/react";
import { AnimatePresence, motion } from "framer-motion";
import { useEffect } from "react";
import type { MilestoneInfo } from "../api/types";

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

interface MilestoneCelebrationProps {
  milestone: MilestoneInfo | null;
  onDismiss: () => void;
}

export default function MilestoneCelebration({
  milestone,
  onDismiss,
}: MilestoneCelebrationProps) {
  useEffect(() => {
    if (!milestone) return;
    const timer = setTimeout(onDismiss, 4000);
    return () => clearTimeout(timer);
  }, [milestone, onDismiss]);

  return (
    <AnimatePresence>
      {milestone && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.3 }}
          style={{
            position: "fixed",
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            zIndex: 1000,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            backgroundColor: "rgba(0, 0, 0, 0.5)",
            cursor: "pointer",
          }}
          onClick={onDismiss}
        >
          <motion.div
            initial={{ scale: 0.3, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            exit={{ scale: 0.3, opacity: 0 }}
            transition={{
              type: "spring",
              stiffness: 260,
              damping: 20,
            }}
          >
            <Box
              bg="white"
              borderRadius="2xl"
              p={8}
              textAlign="center"
              shadow="2xl"
              maxW="360px"
              mx={4}
            >
              <motion.div
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                transition={{
                  type: "spring",
                  stiffness: 200,
                  damping: 12,
                  delay: 0.2,
                }}
              >
                <Text fontSize="5xl" mb={2}>
                  {MILESTONE_EMOJIS[milestone.milestone_type] ?? "🏆"}
                </Text>
              </motion.div>

              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.4 }}
              >
                <Text fontSize="xs" color="fg.muted" textTransform="uppercase" letterSpacing="wider">
                  Milestone Unlocked
                </Text>
                <Heading size="lg" mt={1} mb={2}>
                  {milestone.label}
                </Heading>
                <Text fontSize="sm" color="fg.muted">
                  {milestone.description}
                </Text>
              </motion.div>

              <Flex justify="center" mt={4} gap={1}>
                {["🎉", "✨", "🎊", "⭐", "🎉"].map((emoji, i) => (
                  <motion.span
                    key={i}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.5 + i * 0.1 }}
                    style={{ fontSize: "1.25rem" }}
                  >
                    {emoji}
                  </motion.span>
                ))}
              </Flex>
            </Box>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
