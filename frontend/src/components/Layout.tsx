import { Box } from "@chakra-ui/react";
import type { ReactNode } from "react";
import NavBar from "./NavBar";

interface LayoutProps {
  children: ReactNode;
}

export default function Layout({ children }: LayoutProps) {
  return (
    <Box minH="100vh" bg="surface.page">
      <NavBar />
      <Box as="main">{children}</Box>
    </Box>
  );
}
