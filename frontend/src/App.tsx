import { ChakraProvider } from "@chakra-ui/react";
import { BrowserRouter, Route, Routes } from "react-router-dom";

import Layout from "./components/Layout";
import { Toaster } from "./components/Toaster";
import AddBook from "./pages/AddBook";
import BookDetail from "./pages/BookDetail";
import Dashboard from "./pages/Dashboard";
import Settings from "./pages/Settings";
import StreakCenter from "./pages/StreakCenter";
import { system } from "./theme";

function App() {
  return (
    <ChakraProvider value={system}>
      <BrowserRouter>
        <Layout>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/add" element={<AddBook />} />
            <Route path="/book/:id" element={<BookDetail />} />
            <Route path="/streaks" element={<StreakCenter />} />
            <Route path="/settings" element={<Settings />} />
          </Routes>
        </Layout>
      </BrowserRouter>
      <Toaster />
    </ChakraProvider>
  );
}

export default App;
