import { StrictMode, useEffect } from "react";
import { createRoot } from "react-dom/client";
import "./styles/fonts.css";
import "./styles/tokens.css";
import "./styles/global.css";
import App from "./App.jsx";
import { initAccessibleValidation } from "./utils/ariaValidation.js";

function Root() {
  useEffect(() => {
    const cleanupValidation = initAccessibleValidation();

    // Prevent dragging or saving images so the web app behaves like a native app
    const preventImageDrag = (e) => {
      if (e.target?.tagName === "IMG") e.preventDefault();
    };
    const preventImageContextMenu = (e) => {
      if (e.target?.tagName === "IMG") e.preventDefault();
    };

    document.addEventListener("dragstart", preventImageDrag);
    document.addEventListener("contextmenu", preventImageContextMenu);

    return () => {
      cleanupValidation();
      document.removeEventListener("dragstart", preventImageDrag);
      document.removeEventListener("contextmenu", preventImageContextMenu);
    };
  }, []);
  return <App />;
}

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <Root />
  </StrictMode>
);
