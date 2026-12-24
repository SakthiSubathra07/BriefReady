import { CloudOff, Cpu, Moon, Sun } from "lucide-react";
import { useState, useContext } from "react";
import { useProject } from "../../store/projectStore";
import { Workspace } from "../../workspace";
import { LogOut } from "lucide-react";
import Logo from "./Logo";
import { Button } from "../common/Controls";

const key = "briefready.theme";
export function initializeTheme() {
  try {
    document.documentElement.dataset.theme =
      localStorage.getItem(key) === "day" ? "day" : "night";
  } catch {
    document.documentElement.dataset.theme = "night";
  }
}
export default function Navbar() {
  const workspace = useContext(Workspace);
  const server = useProject((s) => s.server);
  const [day, setDay] = useState(
    document.documentElement.dataset.theme === "day",
  );
  const label = day ? "Switch to night mode" : "Switch to day mode";
  function toggle() {
    const theme = day ? "night" : "day";
    document.documentElement.dataset.theme = theme;
    setDay(!day);
    try {
      localStorage.setItem(key, theme);
    } catch {
      /* Browser storage may be disabled. The active page keeps the selected theme. */
    }
  }
  return (
    <header>
      <nav aria-label="BriefReady">
        <Logo />
        {workspace && (
          <div className="workspaceName" title={workspace.name}>
            {workspace.name}
          </div>
        )}
        <div className="mode">
          {server && (
            <small>
              {server.mode === "demo" ? (
                <>
                  <CloudOff />
                  Offline demo
                </>
              ) : (
                <>
                  <Cpu />
                  Live mode
                </>
              )}
            </small>
          )}
          <Button
            className="switch"
            aria-label={label}
            title={label}
            onClick={toggle}
          >
            {day ? <Moon /> : <Sun />}
          </Button>
          {workspace && (
            <Button
              className="switch"
              title="Log out"
              aria-label="Log out"
              onClick={workspace.leave}
            >
              <LogOut />
            </Button>
          )}
        </div>
      </nav>
    </header>
  );
}
