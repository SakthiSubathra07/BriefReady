import { Layers, CloudOff, Cpu } from "lucide-react";
import { useProject } from "../../store/projectStore";
export default function Navbar() {
  const server = useProject((s) => s.server);
  return (
    <header>
      <nav>
        <strong>
          <i>
            <Layers size={22} />
          </i>
          BriefReady
        </strong>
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
                {import.meta.env.PROD ? "Live mode" : "Local model"}
              </>
            )}
          </small>
        )}
      </nav>
    </header>
  );
}
