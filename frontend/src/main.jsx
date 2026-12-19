import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
// Both fonts are drawn for Hindi and English together. They are part of the site, so no other server is asked.
import "@fontsource-variable/baloo-2";
import "@fontsource/mukta/400.css";
import "@fontsource/mukta/700.css";
import "./styles.css";

createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
