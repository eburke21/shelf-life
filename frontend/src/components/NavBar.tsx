import { Box, Flex, HStack, Text } from "@chakra-ui/react";
import { useLocation, useNavigate } from "react-router-dom";

const NAV_ITEMS = [
  { path: "/", label: "Shelf", icon: "📚" },
  { path: "/add", label: "Add", icon: "➕" },
  { path: "/streaks", label: "Streaks", icon: "🔥" },
  { path: "/settings", label: "Settings", icon: "⚙️" },
];

export default function NavBar() {
  const navigate = useNavigate();
  const location = useLocation();

  return (
    <Box
      borderBottomWidth="1px"
      bg="surface.card"
      position="sticky"
      top={0}
      zIndex={10}
    >
      <Flex
        maxW="800px"
        mx="auto"
        px={4}
        h="56px"
        align="center"
        justify="space-between"
      >
        <Text
          fontWeight="bold"
          fontSize="lg"
          cursor="pointer"
          onClick={() => navigate("/")}
          color="text.brand"
        >
          ShelfLife
        </Text>

        <HStack gap={1}>
          {NAV_ITEMS.map((item) => {
            const isActive =
              item.path === "/"
                ? location.pathname === "/"
                : location.pathname.startsWith(item.path);
            return (
              <Box
                key={item.path}
                as="button"
                onClick={() => navigate(item.path)}
                aria-current={isActive ? "page" : undefined}
                px={3}
                py={2}
                borderRadius="md"
                fontSize="sm"
                fontWeight={isActive ? "semibold" : "normal"}
                color={isActive ? "text.brand" : "fg.muted"}
                bg={isActive ? "surface.muted" : "transparent"}
                _hover={{ bg: "surface.muted" }}
                transition="all 0.15s"
                display="flex"
                alignItems="center"
                gap={1}
              >
                <Text fontSize="sm" display={{ base: "block", md: "block" }}>
                  {item.icon}
                </Text>
                <Text display={{ base: "none", md: "block" }}>{item.label}</Text>
              </Box>
            );
          })}
        </HStack>
      </Flex>
    </Box>
  );
}
