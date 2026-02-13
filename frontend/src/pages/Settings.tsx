import { Box, Flex, Heading, Skeleton, Stack, Text } from "@chakra-ui/react";
import { useColorMode } from "../hooks/useColorMode";
import { useEffect, useState } from "react";
import { getRankingConfig, updateRankingConfig } from "../api/ranking";
import type { RankingConfig } from "../api/types";
import { toaster } from "../components/Toaster";
import WeightSliders from "../components/WeightSliders";

function ColorModeToggle() {
  const { colorMode, toggleColorMode } = useColorMode();

  return (
    <Flex
      justify="space-between"
      align="center"
      p={4}
      borderWidth="1px"
      borderRadius="lg"
    >
      <Box>
        <Text fontWeight="semibold" fontSize="sm">
          Appearance
        </Text>
        <Text fontSize="xs" color="fg.muted">
          {colorMode === "dark" ? "Dark mode is on" : "Light mode is on"}
        </Text>
      </Box>
      <Box
        as="button"
        onClick={toggleColorMode}
        px={3}
        py={1.5}
        borderRadius="md"
        fontSize="sm"
        borderWidth="1px"
        _hover={{ bg: "surface.muted" }}
        transition="all 0.15s"
      >
        {colorMode === "dark" ? "☀️ Light" : "🌙 Dark"}
      </Box>
    </Flex>
  );
}

export default function Settings() {
  const [config, setConfig] = useState<RankingConfig | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getRankingConfig()
      .then(setConfig)
      .catch(() =>
        toaster.create({ title: "Failed to load settings", type: "error" }),
      )
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (updated: RankingConfig) => {
    try {
      const saved = await updateRankingConfig(updated);
      setConfig(saved);
      toaster.create({
        title: "Ranking weights updated",
        description: "Your shelf will reorder on next load",
        type: "success",
      });
    } catch {
      toaster.create({ title: "Failed to save settings", type: "error" });
    }
  };

  if (loading || !config) {
    return (
      <Box maxW="600px" mx="auto" p={6}>
        <Heading size="lg" mb={6}>
          Settings
        </Heading>
        <Stack gap={6}>
          {[1, 2, 3, 4, 5].map((i) => (
            <Skeleton key={i} height="40px" borderRadius="md" />
          ))}
        </Stack>
      </Box>
    );
  }

  return (
    <Box maxW="600px" mx="auto" p={6}>
      <Heading size="lg" mb={6}>
        Settings
      </Heading>

      <Stack gap={8}>
        <ColorModeToggle />

        <Box>
          <Heading size="md" mb={4}>
            Ranking Weights
          </Heading>
          <WeightSliders config={config} onSave={handleSave} />
        </Box>
      </Stack>
    </Box>
  );
}
