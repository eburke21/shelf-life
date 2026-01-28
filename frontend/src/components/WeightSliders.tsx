import {
  Box,
  Button,
  Flex,
  HStack,
  SliderControl,
  SliderLabel,
  SliderRange,
  SliderRoot,
  SliderThumb,
  SliderTrack,
  SliderValueText,
  Stack,
  Text,
} from "@chakra-ui/react";
import { useState } from "react";
import type { RankingConfig } from "../api/types";

const DEFAULTS: RankingConfig = {
  mood_match_weight: 0.3,
  recency_weight: 0.25,
  user_priority_weight: 0.2,
  tag_similarity_weight: 0.15,
  diversity_penalty_weight: 0.1,
  half_life_days: 14,
};

const WEIGHT_FIELDS = [
  {
    key: "mood_match_weight" as const,
    label: "Mood Match",
    color: "#4A90D9",
  },
  { key: "recency_weight" as const, label: "Recency", color: "#50C878" },
  {
    key: "user_priority_weight" as const,
    label: "Priority",
    color: "#D4A574",
  },
  {
    key: "tag_similarity_weight" as const,
    label: "Tag Similarity",
    color: "#9B59B6",
  },
  {
    key: "diversity_penalty_weight" as const,
    label: "Diversity Penalty",
    color: "#E74C3C",
  },
];

interface Props {
  config: RankingConfig;
  onSave: (config: RankingConfig) => void;
}

export default function WeightSliders({ config, onSave }: Props) {
  const [weights, setWeights] = useState<RankingConfig>({ ...config });

  const handleWeightChange = (
    key: keyof RankingConfig,
    value: number,
  ) => {
    setWeights((prev) => ({ ...prev, [key]: value }));
  };

  // Compute normalized preview of additive weights
  const additiveKeys = [
    "mood_match_weight",
    "recency_weight",
    "user_priority_weight",
    "tag_similarity_weight",
  ] as const;
  const additiveTotal = additiveKeys.reduce((s, k) => s + weights[k], 0);

  return (
    <Stack gap={6}>
      <Text fontSize="sm" color="fg.muted">
        Adjust how much each signal contributes to your shelf ranking. The four
        additive weights are normalized to sum to 100%.
      </Text>

      {WEIGHT_FIELDS.map((field) => (
        <Box key={field.key}>
          <SliderRoot
            min={0}
            max={100}
            step={1}
            value={[Math.round(weights[field.key] * 100)]}
            onValueChange={(details) =>
              handleWeightChange(field.key, details.value[0] / 100)
            }
          >
            <Flex justify="space-between" mb={1}>
              <SliderLabel fontSize="sm" fontWeight="medium">
                {field.label}
              </SliderLabel>
              <SliderValueText fontSize="sm" color="fg.muted">
                {Math.round(weights[field.key] * 100)}%
              </SliderValueText>
            </Flex>
            <SliderControl>
              <SliderTrack>
                <SliderRange style={{ background: field.color }} />
              </SliderTrack>
              <SliderThumb index={0} />
            </SliderControl>
          </SliderRoot>
        </Box>
      ))}

      {/* Normalization preview */}
      {additiveTotal > 0 && (
        <Box p={3} bg="gray.50" borderRadius="md">
          <Text fontSize="xs" fontWeight="semibold" mb={2}>
            Effective weights (normalized)
          </Text>
          <HStack gap={4} flexWrap="wrap">
            {additiveKeys.map((k) => {
              const field = WEIGHT_FIELDS.find((f) => f.key === k);
              const pct = ((weights[k] / additiveTotal) * 100).toFixed(0);
              return (
                <Text key={k} fontSize="xs" color="fg.muted">
                  <Text as="span" color={field?.color} fontWeight="bold">
                    {pct}%
                  </Text>{" "}
                  {field?.label}
                </Text>
              );
            })}
          </HStack>
        </Box>
      )}

      {/* Half-life slider */}
      <Box>
        <SliderRoot
          min={7}
          max={60}
          step={1}
          value={[Math.round(weights.half_life_days)]}
          onValueChange={(details) =>
            handleWeightChange("half_life_days", details.value[0])
          }
        >
          <Flex justify="space-between" mb={1}>
            <SliderLabel fontSize="sm" fontWeight="medium">
              Recency Half-Life
            </SliderLabel>
            <SliderValueText fontSize="sm" color="fg.muted">
              {Math.round(weights.half_life_days)} days
            </SliderValueText>
          </Flex>
          <SliderControl>
            <SliderTrack>
              <SliderRange />
            </SliderTrack>
            <SliderThumb index={0} />
          </SliderControl>
        </SliderRoot>
        <Text fontSize="xs" color="fg.muted" mt={1}>
          Books lose half their recency score after this many days
        </Text>
      </Box>

      {/* Actions */}
      <HStack gap={3} justify="flex-end" pt={4}>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setWeights({ ...DEFAULTS })}
        >
          Reset to Defaults
        </Button>
        <Button size="sm" onClick={() => onSave(weights)}>
          Save
        </Button>
      </HStack>
    </Stack>
  );
}
