import { useCallback, useEffect, useState } from "react";

type ColorMode = "light" | "dark";

function getInitialMode(): ColorMode {
  if (typeof window === "undefined") return "light";
  const stored = localStorage.getItem("shelflife-color-mode");
  if (stored === "dark" || stored === "light") return stored;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export function useColorMode() {
  const [colorMode, setColorMode] = useState<ColorMode>(getInitialMode);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", colorMode === "dark");
    document.documentElement.style.colorScheme = colorMode;
    localStorage.setItem("shelflife-color-mode", colorMode);
  }, [colorMode]);

  const toggleColorMode = useCallback(() => {
    setColorMode((prev) => (prev === "light" ? "dark" : "light"));
  }, []);

  return { colorMode, toggleColorMode };
}
