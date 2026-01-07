import { ChakraProvider } from "@chakra-ui/react";
import { BrowserRouter, Route, Routes } from "react-router-dom";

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
          <Route path="/" element={<Placeholder name="Dashboard" />} />
          <Route path="/add" element={<Placeholder name="Add Book" />} />
          <Route
            path="/book/:id"
            element={<Placeholder name="Book Detail" />}
          />
          <Route path="/streaks" element={<Placeholder name="Streaks" />} />
          <Route path="/settings" element={<Placeholder name="Settings" />} />
        </Routes>
      </BrowserRouter>
    </ChakraProvider>
  );
}

export default App;
