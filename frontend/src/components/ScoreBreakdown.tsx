import { Box, HStack, Stack, Text } from "@chakra-ui/react";
import {
  Bar,
  BarChart,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { WeightedBreakdown } from "../api/types";

const FACTOR_CONFIG = [
  { key: "mood_match" as const, label: "Mood Match", color: "#4A90D9" },
  { key: "recency_decay" as const, label: "Recency", color: "#50C878" },
  { key: "user_priority" as const, label: "Priority", color: "#D4A574" },
  { key: "tag_similarity" as const, label: "Tag Match", color: "#9B59B6" },
  {
    key: "diversity_penalty" as const,
    label: "Diversity",
    color: "#E74C3C",
  },
];

interface Props {
  breakdown: WeightedBreakdown;
  finalScore: number;
}

export default function ScoreBreakdown({ breakdown, finalScore }: Props) {
  const data = FACTOR_CONFIG.map((f) => ({
    name: f.label,
    value: breakdown[f.key],
    color: f.color,
  }));

  // Top 2 contributing factors by absolute value, excluding penalty
  const sorted = [...data]
    .filter((d) => d.name !== "Diversity")
    .sort((a, b) => Math.abs(b.value) - Math.abs(a.value));
  const topTwo = sorted.slice(0, 2).map((d) => d.name);

  return (
    <Stack gap={3}>
      <HStack justify="space-between">
        <Text fontWeight="semibold" fontSize="sm">
          Score Breakdown
        </Text>
        <Text fontSize="sm" color="fg.muted">
          Final: {(finalScore * 100).toFixed(0)}%
        </Text>
      </HStack>

      <Box h="180px">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={data}
            layout="vertical"
            margin={{ left: 80, right: 20 }}
          >
            <XAxis
              type="number"
              domain={[-0.15, 0.35]}
              tickFormatter={(v: number) => `${(v * 100).toFixed(0)}%`}
            />
            <YAxis
              type="category"
              dataKey="name"
              width={80}
              fontSize={12}
            />
            <Tooltip
              formatter={(value) => `${(Number(value) * 100).toFixed(1)}%`}
            />
            <Bar dataKey="value" radius={[0, 4, 4, 0]}>
              {data.map((entry) => (
                <Cell key={entry.name} fill={entry.color} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </Box>

      <Text fontSize="xs" color="fg.muted" textAlign="center">
        {topTwo[0]} and {topTwo[1]} are driving this ranking
      </Text>
    </Stack>
  );
}
