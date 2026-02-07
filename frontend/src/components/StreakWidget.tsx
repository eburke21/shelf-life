import { Box, Flex, Text } from "@chakra-ui/react";
import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import type { StreakStatus } from "../api/types";

function getFlameStyle(streak: number): {
  size: string;
  color: string;
  glow: boolean;
  pulse: boolean;
} {
  if (streak >= 30) return { size: "2xl", color: "#FF6B00", glow: true, pulse: true };
  if (streak >= 15) return { size: "2xl", color: "#FF8C00", glow: false, pulse: true };
  if (streak >= 8) return { size: "xl", color: "#FFA500", glow: false, pulse: false };
  if (streak >= 4) return { size: "lg", color: "#FFB347", glow: false, pulse: false };
  return { size: "md", color: "#FFC87C", glow: false, pulse: false };
}

export default function StreakWidget({ streak }: { streak: StreakStatus }) {
  const navigate = useNavigate();
  const flame = getFlameStyle(streak.current_streak);
  const next = streak.next_milestone;
  const progressPct = next ? Math.round((next.progress / next.target) * 100) : 0;

  return (
    <Box
      p={3}
      mb={4}
      borderWidth="1px"
      borderRadius="lg"
      cursor="pointer"
      onClick={() => navigate("/streaks")}
      _hover={{ bg: "gray.50", shadow: "sm" }}
      transition="all 0.15s"
    >
      <Flex align="center" gap={3}>
        {/* Flame */}
        <motion.div
          animate={
            flame.pulse
              ? { scale: [1, 1.15, 1] }
              : undefined
          }
          transition={
            flame.pulse
              ? { duration: 1.5, repeat: Infinity, ease: "easeInOut" }
              : undefined
          }
        >
          <Text
            fontSize={flame.size}
            lineHeight={1}
            style={
              flame.glow
                ? { filter: "drop-shadow(0 0 6px #FF6B00)" }
                : undefined
            }
          >
            {"🔥"}
          </Text>
        </motion.div>

        {/* Stats */}
        <Box flex={1}>
          <Flex align="baseline" gap={1}>
            <Text fontWeight="bold" fontSize="lg" lineHeight={1}>
              {streak.current_streak}
            </Text>
            <Text fontSize="xs" color="fg.muted">
              day streak
            </Text>
          </Flex>

          {/* Next milestone progress */}
          {next && (
            <Box mt={1}>
              <Flex justify="space-between" mb={0.5}>
                <Text fontSize="xs" color="fg.muted">
                  {next.progress}/{next.target} → {next.label}
                </Text>
              </Flex>
              <Box h="4px" bg="gray.100" borderRadius="full" overflow="hidden">
                <Box
                  h="full"
                  bg="orange.400"
                  borderRadius="full"
                  style={{ width: `${progressPct}%` }}
                  transition="width 0.3s"
                />
              </Box>
            </Box>
          )}
        </Box>

        {/* Pace stat */}
        {streak.reading_pace.books_per_month > 0 && (
          <Text fontSize="xs" color="fg.muted" textAlign="right">
            {streak.reading_pace.books_per_month} books/mo
          </Text>
        )}
      </Flex>
    </Box>
  );
}
