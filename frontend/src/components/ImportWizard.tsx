import {
  Badge,
  Box,
  Button,
  Flex,
  HStack,
  Heading,
  Image,
  Stack,
  Text,
} from "@chakra-ui/react";
import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { importBooks } from "../api/books";
import type { ImportPreview, ImportResult } from "../api/types";
import { toaster } from "./Toaster";

type Step = "upload" | "preview" | "result";

export default function ImportWizard() {
  const [step, setStep] = useState<Step>("upload");
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [preview, setPreview] = useState<ImportPreview | null>(null);
  const [result, setResult] = useState<ImportResult | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  const handleFileSelect = (selectedFile: File) => {
    if (!selectedFile.name.toLowerCase().endsWith(".csv")) {
      toaster.create({
        title: "Invalid file type",
        description: "Please select a CSV file.",
        type: "error",
      });
      return;
    }
    setFile(selectedFile);
  };

  const handlePreview = async () => {
    if (!file) return;
    setLoading(true);
    try {
      const data = await importBooks(file, true);
      if (data.preview) {
        setPreview(data as ImportPreview);
        setStep("preview");
      }
    } catch {
      toaster.create({
        title: "Import failed",
        description: "Could not parse the CSV file.",
        type: "error",
      });
    } finally {
      setLoading(false);
    }
  };

  const handleExecute = async () => {
    if (!file) return;
    setLoading(true);
    try {
      const data = await importBooks(file, false);
      if (!data.preview) {
        setResult(data as ImportResult);
        setStep("result");
        toaster.create({
          title: "Import complete!",
          description: `${(data as ImportResult).imported} books added to your shelf.`,
          type: "success",
        });
      }
    } catch {
      toaster.create({
        title: "Import failed",
        description: "Something went wrong during import.",
        type: "error",
      });
    } finally {
      setLoading(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile) handleFileSelect(droppedFile);
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
  };

  // Step 1: Upload
  if (step === "upload") {
    return (
      <Stack gap={4}>
        <Box
          p={8}
          borderWidth="2px"
          borderStyle="dashed"
          borderRadius="lg"
          textAlign="center"
          cursor="pointer"
          _hover={{ borderColor: "blue.400", bg: "blue.50" }}
          onDrop={handleDrop}
          onDragOver={handleDragOver}
          onClick={() => fileInputRef.current?.click()}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv"
            style={{ display: "none" }}
            onChange={(e) => {
              const selected = e.target.files?.[0];
              if (selected) handleFileSelect(selected);
            }}
          />
          <Text fontSize="lg" fontWeight="medium" mb={2}>
            Drop your Goodreads CSV here
          </Text>
          <Text color="fg.muted" fontSize="sm">
            or click to browse. Export from Goodreads &rarr; My Books &rarr;
            Import/Export.
          </Text>
        </Box>

        {file && (
          <Flex
            align="center"
            justify="space-between"
            p={3}
            borderWidth="1px"
            borderRadius="md"
          >
            <Text fontSize="sm">
              {file.name}{" "}
              <Text as="span" color="fg.muted">
                ({(file.size / 1024).toFixed(1)} KB)
              </Text>
            </Text>
            <Button
              size="sm"
              onClick={handlePreview}
              loading={loading}
            >
              Preview Import
            </Button>
          </Flex>
        )}
      </Stack>
    );
  }

  // Step 2: Preview
  if (step === "preview" && preview) {
    return (
      <Stack gap={4}>
        <Heading size="md">Import Preview</Heading>

        <HStack gap={4}>
          <Badge colorPalette="green" size="lg">
            {preview.matched} matched
          </Badge>
          {preview.skipped_duplicates > 0 && (
            <Badge colorPalette="yellow" size="lg">
              {preview.skipped_duplicates} duplicates
            </Badge>
          )}
          {preview.unmatched > 0 && (
            <Badge colorPalette="red" size="lg">
              {preview.unmatched} unmatched
            </Badge>
          )}
        </HStack>

        {/* Matched books list */}
        {preview.matched_books.length > 0 && (
          <Box>
            <Text fontWeight="semibold" mb={2}>
              Books to import:
            </Text>
            <Stack gap={2} maxH="300px" overflowY="auto">
              {preview.matched_books.map((book, i) => (
                <Flex
                  key={`${book.title}-${i}`}
                  p={2}
                  borderWidth="1px"
                  borderRadius="md"
                  gap={3}
                  align="center"
                >
                  {book.cover_url ? (
                    <Image
                      src={book.cover_url}
                      alt={book.title}
                      width="40px"
                      height="56px"
                      objectFit="cover"
                      borderRadius="sm"
                      flexShrink={0}
                    />
                  ) : (
                    <Box
                      width="40px"
                      height="56px"
                      bg="gray.100"
                      borderRadius="sm"
                      flexShrink={0}
                    />
                  )}
                  <Box minW={0}>
                    <Text fontSize="sm" fontWeight="medium" lineClamp={1}>
                      {book.title}
                    </Text>
                    <Text fontSize="xs" color="fg.muted">
                      {book.author}
                    </Text>
                  </Box>
                </Flex>
              ))}
            </Stack>
          </Box>
        )}

        {/* Unmatched titles */}
        {preview.unmatched_titles.length > 0 && (
          <Box>
            <Text fontWeight="semibold" mb={2} color="red.600">
              Not found in Open Library:
            </Text>
            <Stack gap={1}>
              {preview.unmatched_titles.map((title) => (
                <Text key={title} fontSize="sm" color="fg.muted">
                  {title}
                </Text>
              ))}
            </Stack>
          </Box>
        )}

        <HStack gap={3}>
          <Button
            onClick={handleExecute}
            loading={loading}
          >
            Import {preview.matched + preview.unmatched} Books
          </Button>
          <Button
            variant="ghost"
            onClick={() => {
              setStep("upload");
              setPreview(null);
              setFile(null);
            }}
          >
            Cancel
          </Button>
        </HStack>
      </Stack>
    );
  }

  // Step 3: Result
  if (step === "result" && result) {
    return (
      <Stack gap={4} textAlign="center" py={4}>
        <Heading size="md">Import Complete</Heading>

        <HStack gap={4} justify="center">
          <Badge colorPalette="green" size="lg">
            {result.imported} imported
          </Badge>
          {result.skipped_duplicates > 0 && (
            <Badge colorPalette="yellow" size="lg">
              {result.skipped_duplicates} skipped
            </Badge>
          )}
        </HStack>

        {result.unmatched_titles.length > 0 && (
          <Text fontSize="sm" color="fg.muted">
            {result.unmatched} books imported without Open Library metadata.
          </Text>
        )}

        <Button onClick={() => navigate("/")}>View Your Shelf</Button>
      </Stack>
    );
  }

  return null;
}
