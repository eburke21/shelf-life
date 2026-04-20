import {
  Box,
  Button,
  Flex,
  Grid,
  Input,
  Text,
} from "@chakra-ui/react";
import { AnimatePresence, motion } from "framer-motion";
import { useEffect, useRef, useState } from "react";
import { submitMood } from "../api/mood";
import type { MoodCheckInResponse } from "../api/types";
import { toaster } from "./Toaster";

const EMOJI_OPTIONS = [
  { emoji: "😊", label: "Happy" },
  { emoji: "😤", label: "Stressed" },
  { emoji: "😴", label: "Tired" },
  { emoji: "🤓", label: "Focused" },
  { emoji: "😢", label: "Sad" },
  { emoji: "🥳", label: "Celebratory" },
  { emoji: "😌", label: "Calm" },
  { emoji: "🤯", label: "Overwhelmed" },
  { emoji: "😶", label: "Numb" },
  { emoji: "🔥", label: "Energized" },
  { emoji: "🌧️", label: "Melancholy" },
  { emoji: "💪", label: "Determined" },
] as const;

interface MoodCheckInProps {
  onMoodSubmit: (response: MoodCheckInResponse) => void;
}

export default function MoodCheckIn({ onMoodSubmit }: MoodCheckInProps) {
  const [selectedEmoji, setSelectedEmoji] = useState<string | null>(null);
  const [text, setText] = useState("");
  const [showText, setShowText] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [collapsed, setCollapsed] = useState(false);

  // Track the collapse timer so a rapid re-submit (or unmount) cancels the
  // previous one — otherwise we leak timers and risk setState on unmounted.
  const collapseTimerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (collapseTimerRef.current !== null) {
        window.clearTimeout(collapseTimerRef.current);
      }
    };
  }, []);

  const handleSubmit = async () => {
    if (!selectedEmoji) return;

    // Cancel any pending collapse from a previous submit.
    if (collapseTimerRef.current !== null) {
      window.clearTimeout(collapseTimerRef.current);
      collapseTimerRef.current = null;
    }

    setSubmitting(true);
    try {
      const response = await submitMood(
        selectedEmoji,
        text.trim() || undefined,
      );
      onMoodSubmit(response);

      if (response.used_fallback) {
        toaster.create({
          title: "Mood logged",
          description:
            "AI interpretation unavailable — using emoji mood.",
          type: "info",
        });
      } else {
        toaster.create({
          title: "Mood logged!",
          description:
            response.mood_vector.summary ?? "Your shelf will reflect your mood.",
          type: "success",
        });
      }

      // Brief display then collapse — cancellable on resubmit/unmount.
      collapseTimerRef.current = window.setTimeout(() => {
        setCollapsed(true);
        collapseTimerRef.current = null;
      }, 1500);
    } catch {
      toaster.create({
        title: "Check-in failed",
        description: "Could not save mood. Please try again.",
        type: "error",
      });
    } finally {
      setSubmitting(false);
    }
  };

  const handleReset = () => {
    setSelectedEmoji(null);
    setText("");
    setShowText(false);
    setCollapsed(false);
  };

  if (collapsed) {
    return (
      <Box
        p={3}
        mb={6}
        borderWidth="1px"
        borderRadius="lg"
        cursor="pointer"
        onClick={handleReset}
        _hover={{ bg: "gray.50" }}
      >
        <Flex align="center" justify="center" gap={2}>
          <Text fontSize="lg">{selectedEmoji}</Text>
          <Text fontSize="sm" color="fg.muted">
            Mood logged — click to check in again
          </Text>
        </Flex>
      </Box>
    );
  }

  return (
    <Box p={4} mb={6} borderWidth="1px" borderRadius="lg">
      <Text fontWeight="semibold" mb={3} textAlign="center">
        How are you feeling?
      </Text>

      <Grid
        templateColumns={{ base: "repeat(3, 1fr)", md: "repeat(4, 1fr)" }}
        gap={2}
        mb={selectedEmoji ? 3 : 0}
      >
        {EMOJI_OPTIONS.map(({ emoji, label }) => (
          <Box
            key={emoji}
            as="button"
            onClick={() => setSelectedEmoji(emoji)}
            p={2}
            borderRadius="md"
            textAlign="center"
            cursor="pointer"
            borderWidth="2px"
            borderColor={
              selectedEmoji === emoji ? "blue.500" : "transparent"
            }
            bg={selectedEmoji === emoji ? "blue.50" : "transparent"}
            _hover={{ bg: selectedEmoji === emoji ? "blue.50" : "gray.50" }}
            transition="all 0.15s"
            transform={selectedEmoji === emoji ? "scale(1.1)" : "scale(1)"}
          >
            <Text fontSize="2xl" lineHeight={1}>
              {emoji}
            </Text>
            <Text fontSize="xs" color="fg.muted" mt={1}>
              {label}
            </Text>
          </Box>
        ))}
      </Grid>

      <AnimatePresence>
        {selectedEmoji && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.2 }}
          >
            {!showText ? (
              <Text
                fontSize="sm"
                color="blue.500"
                cursor="pointer"
                textAlign="center"
                mb={3}
                onClick={() => setShowText(true)}
                _hover={{ textDecoration: "underline" }}
              >
                + Add a note (optional)
              </Text>
            ) : (
              <Input
                placeholder="What's on your mind? (optional)"
                value={text}
                onChange={(e) => setText(e.target.value)}
                size="sm"
                mb={3}
                autoFocus
              />
            )}

            <Flex justify="center">
              <Button
                onClick={handleSubmit}
                loading={submitting}
                size="sm"
              >
                Check In
              </Button>
            </Flex>
          </motion.div>
        )}
      </AnimatePresence>
    </Box>
  );
}
