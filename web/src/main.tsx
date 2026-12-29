import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import { serverCoach } from "./coach";
import "./fonts";
import { createPlayer } from "./player";
import { record } from "./recorder";
import "./styles.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App coach={serverCoach} record={record} player={createPlayer()} />
  </StrictMode>,
);
