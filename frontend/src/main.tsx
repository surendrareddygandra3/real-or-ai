import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter } from "react-router";
import { RouterProvider } from "react-router/dom";
import { UserProvider } from "./parts/UserContext";
import { routes } from "./routes";
import "./styles/base.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <UserProvider>
      <RouterProvider router={createBrowserRouter(routes)} />
    </UserProvider>
  </StrictMode>,
);
