import { ArrowRight, FileText, FlaskConical, Info } from "lucide-react";
import { useEffect } from "react";
import { useProject } from "../../store/projectStore";
import * as api from "../../services/api";
import ErrorState from "../common/ErrorState";
import LoadingState from "../common/LoadingState";
const set = useProject.setState;
async function run(busy: string, action: () => Promise<void>) {
  if (useProject.getState().busy) return;
  set({ busy, error: undefined });
  try {
    await action();
  } catch (e) {
    set({ error: e instanceof Error ? e.message : "Please retry." });
  } finally {
    set({ busy: undefined });
  }
}
function connect() {
  return run("Connecting…", async () => set({ server: await api.health() }));
}
export default function RequestInput() {
  const { text, server, busy, error } = useProject();
  useEffect(() => {
    void connect();
  }, []);
  const count = Array.from(text).length;
  const tooLong = server && count > server.limit;
  function edit(text: string) {
    set({ text, project: undefined, error: undefined });
  }
  return (
    <>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (server && text.trim() && !tooLong)
            void run(
              "Extracting requirements and checking evidence…",
              async () => set({ project: await api.analyze(text) }),
            );
        }}
      >
        <div className="row">
          <label htmlFor="request">
            <FileText />
            Client request
          </label>
          <button
            type="button"
            disabled={!server || !!busy}
            onClick={() =>
              run("Loading sample…", async () => {
                const value = await api.sample();
                if (
                  !text ||
                  text === value ||
                  window.confirm("Replace your request with the sample?")
                )
                  edit(value);
              })
            }
          >
            <FlaskConical />
            Load sample
          </button>
        </div>
        <textarea
          id="request"
          value={text}
          disabled={!!busy}
          aria-describedby="notice counter"
          placeholder="Paste a client email, chat message, or project request here…"
          onChange={(e) => edit(e.target.value)}
        />
        <div className="row bottom">
          <small id="counter" className={tooLong ? "red" : ""}>
            {count.toLocaleString("en-US")}{" "}
            {server && "/ " + server.limit.toLocaleString("en-US")} characters
          </small>
          <button
            className="primary"
            aria-label={busy || "Analyze request"}
            disabled={!server || !!busy || !text.trim() || tooLong}
          >
            {busy ? (
              <LoadingState text={busy} />
            ) : (
              <>
                Analyze request <ArrowRight />
              </>
            )}
          </button>
        </div>
        <div id="notice">
          <Info />
          {server?.mode === "demo"
            ? "Demo accepts only the sample. The server receives your text. No model call is made."
            : server
              ? "Analysis sends this text to the backend’s local Ollama service. Remove sensitive details. Analysis can take several minutes."
              : "Waiting for the backend."}
        </div>
      </form>
      {tooLong && (
        <ErrorState message="Shorten the request to fit the character limit." />
      )}
      {error && (
        <ErrorState message={error} retry={!server ? connect : undefined} />
      )}
    </>
  );
}
