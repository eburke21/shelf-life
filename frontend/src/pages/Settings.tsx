import { Box, Button, Heading, Text } from "@chakra-ui/react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { getRankingConfig, updateRankingConfig } from "../api/ranking";
import type { RankingConfig } from "../api/types";
import { toaster } from "../components/Toaster";
import WeightSliders from "../components/WeightSliders";

export default function Settings() {
  const navigate = useNavigate();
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
      navigate("/");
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
        <Text>Loading...</Text>
      </Box>
    );
  }

  return (
    <Box maxW="600px" mx="auto" p={6}>
      <Button variant="ghost" mb={4} onClick={() => navigate("/")}>
        &larr; Back to Shelf
      </Button>
      <Heading size="lg" mb={6}>
        Ranking Settings
      </Heading>
      <WeightSliders config={config} onSave={handleSave} />
    </Box>
  );
}
