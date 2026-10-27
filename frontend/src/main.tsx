import React from "react"; import ReactDOM from "react-dom/client"; import { BrowserRouter, MemoryRouter } from "react-router-dom";
import App from "./App"; import { AuthProvider } from "./auth"; import "./index.css";
const Router = import.meta.env.VITE_MOCK ? MemoryRouter : BrowserRouter;
ReactDOM.createRoot(document.getElementById("root")!).render(<React.StrictMode><Router><AuthProvider><App /></AuthProvider></Router></React.StrictMode>);
