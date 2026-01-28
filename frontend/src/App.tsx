import { ChakraProvider } from "@chakra-ui/react";
import { BrowserRouter, Route, Routes } from "react-router-dom";

import { Toaster } from "./components/Toaster";
import AddBook from "./pages/AddBook";
import BookDetail from "./pages/BookDetail";
import Dashboard from "./pages/Dashboard";
import Settings from "./pages/Settings";
import { system } from "./theme";

function Placeholder({ name }: { name: string }) {
  return (
    <div style={{ padding: "2rem" }}>
      <h1>{name}</h1>
      <p>Coming soon...</p>
    </div>
  );
}

function App() {
  return (
    <ChakraProvider value={system}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/add" element={<AddBook />} />
          <Route path="/book/:id" element={<BookDetail />} />
          <Route path="/streaks" element={<Placeholder name="Streaks" />} />
          <Route path="/settings" element={<Settings />} />
        </Routes>
      </BrowserRouter>
      <Toaster />
    </ChakraProvider>
  );
}

export default App;
