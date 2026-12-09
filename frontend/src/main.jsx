import "./preview-api.js";
import React from "react";
import { createRoot } from "react-dom/client";
import "leaflet/dist/leaflet.css";
import "./styles.css";
import "./staff-theme.css";
import App from "./App.jsx";
import { applyPrefs } from "./prefs.js";

applyPrefs(); // theme + text size before the first paint, so there is no flash

createRoot(document.getElementById("root")).render(<App />);
