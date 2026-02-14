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
        "navy.dark": { value: "#0D1B2A" },
        "cream.dark": { value: "#1A2332" },
        "gold.dark": { value: "#E8B87D" },
      },
    },
    semanticTokens: {
      colors: {
        "surface.page": {
          value: { _light: "{colors.cream}", _dark: "{colors.navy.dark}" },
        },
        "surface.card": {
          value: { _light: "#FFFFFF", _dark: "{colors.cream.dark}" },
        },
        "surface.muted": {
          value: { _light: "{colors.gray.50}", _dark: "{colors.gray.800}" },
        },
        "surface.accent": {
          value: { _light: "{colors.orange.50}", _dark: "rgba(232, 184, 125, 0.1)" },
        },
        "surface.info": {
          value: { _light: "{colors.blue.50}", _dark: "rgba(74, 144, 217, 0.1)" },
        },
        "surface.warning": {
          value: { _light: "{colors.orange.50}", _dark: "rgba(237, 137, 54, 0.1)" },
        },
        "border.default": {
          value: { _light: "{colors.gray.200}", _dark: "{colors.gray.700}" },
        },
        "text.brand": {
          value: { _light: "{colors.navy}", _dark: "{colors.cream}" },
        },
        "accent.primary": {
          value: { _light: "{colors.amber}", _dark: "{colors.gold.dark}" },
        },
      },
    },
  },
});

export const system = createSystem(defaultConfig, config);
