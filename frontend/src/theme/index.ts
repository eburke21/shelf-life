import { createSystem, defaultConfig, defineConfig } from "@chakra-ui/react";

const config = defineConfig({
  theme: {
    tokens: {
      colors: {
        cream: { value: "#FFF8F0" },
        navy: { value: "#1B2A4A" },
        amber: { value: "#D4A574" },
        "amber.light": { value: "#E8C9A0" },
        "navy.light": { value: "#2D4A7A" },
      },
    },
  },
});

export const system = createSystem(defaultConfig, config);
