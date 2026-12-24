import { Button, TextArea } from "../common/Controls";
import { ArrowRight, FileText, FlaskConical, Info } from "lucide-react";
import { useEffect, useState } from "react";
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
export default function RequestInput() {
  const [retryable, setRetryable] = useState(false);
  function connect() {
    return run("Connecting to the API…", async () => {
      try {
        const server = await api.health();
        set({ server });
        setRetryable(false);
      } catch (e) {
        setRetryable(e instanceof api.ApiError && e.retryable);
        throw e;
      }
    });
  }
  const [attempts, setAttempts] = useState(0);
  const { text, server, busy, error } = useProject();
  useEffect(() => {
    void connect();
  }, []);
  useEffect(() => {
    if (!retryable || server || busy || !error || attempts >= 3) return;
    const timer = window.setTimeout(
      () => {
        setAttempts((n) => n + 1);
        void connect();
      },
      1000 * 2 ** attempts,
    );
    return () => window.clearTimeout(timer);
  }, [server, busy, error, attempts, retryable]);
  const count = Array.from(text).length;
  const tooLong = server && count > server.limit;
  function edit(text: string) {
    set(server ? { text, error: undefined } : { text });
  }
  return (
    <>
      <form
        className="request"
        onSubmit={(e) => {
          e.preventDefault();
          if (server && text.trim() && !tooLong)
            void run(
              "Extracting requirements and checking evidence…",
              async () => {
                const project = await api.analyze(text);
                if (
                  useProject.getState().text === text &&
                  !useProject.getState().project
                )
                  set({ project });
              },
            );
        }}
      >
        <TextArea
          label={
            <>
              <FileText />
              Client request
            </>
          }
          error={
            tooLong
              ? "Shorten the request to fit the character limit."
              : undefined
          }
          action={
            <Button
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
            </Button>
          }
          id="request"
          value={text}
          disabled={!!busy && !!server}
          aria-describedby="notice counter"
          placeholder="Paste a client email, chat message, or project request here…"
          onChange={(e) => edit(e.target.value)}
        />
        <div className="row bottom">
          <small id="counter" className={tooLong ? "red" : ""}>
            {count.toLocaleString("en-US")}{" "}
            {server && "/ " + server.limit.toLocaleString("en-US")} characters
          </small>
          <Button
            type="submit"
            variant="primary"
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
          </Button>
        </div>
        <div id="notice">
          <Info />
          {server?.mode === "demo"
            ? "Demo accepts only the sample. The server receives your text. No model call is made."
            : server
              ? "Analysis sends this text to the configured inference service through the backend. Remove sensitive details. Analysis can take several minutes."
              : "Waiting for the backend."}
        </div>
      </form>
      {server && !busy && text.trim() && !tooLong && (
        <Button
          onClick={() =>
            set({
              error: undefined,
              project: {
                projectId: crypto.randomUUID(),
                revision: 0,
                projectType: "Manual project",
                sources: [{ id: "S1", type: "request", text }],
                requirements: [],
                questions: [],
                pendingUpdates: [],
                changeLog: [],
                warnings: [
                  "Manual workspace. No intelligent analysis was completed. Add notes to build a draft.",
                ],
              },
            })
          }
        >
          Continue manually
        </Button>
      )}

      {!server && retryable && attempts < 3 && (
        <p role="status">
          The service may be starting. Retrying automatically. You can keep
          typing.
        </p>
      )}
      {error && (
        <ErrorState message={error} retry={!server ? connect : undefined} />
      )}
    </>
  );
}
