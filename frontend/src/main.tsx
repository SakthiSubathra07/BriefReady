import { createRoot } from "react-dom/client";
import Entry from "./pages/Entry";
import "./index.css";
import { initializeTheme } from "./components/layout/Navbar";
import Portal from "./discovery/Portal";
import "./discovery/hub.css";
import Snow from "./components/layout/Snow";
import Stars from "./components/layout/Stars";
import "./galaxy.css";
initializeTheme();
const token = new URLSearchParams(location.hash.slice(1)).get("invite");
createRoot(document.getElementById("root")!).render(
  <>
    <Stars />
    <Snow />
    {token ? <Portal token={token} /> : <Entry />}
  </>,
);
