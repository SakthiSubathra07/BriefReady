import { useState } from "react";
import { api, type Form } from "./service";

export type Pack = {
  pid: string;
  source: "ai" | "standard";
  questions: Form["questions"];
  concepts: NonNullable<Form["concepts"]>;
};

export default function QuestionEditor({ pid, pack, change }: {
  pid: string;
  pack?: Pack;
  change: (p: Pack) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function generate(button: HTMLButtonElement) {
    const industry = new FormData(button.form!).get("industry");
    setBusy(true);
    setError("");
    try {
      change({ pid, ...(await api<Omit<Pack, "pid">>("draft", { id: pid, industry })) });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Please retry.");
    } finally {
      setBusy(false);
    }
  }
  const set = (questions: Form["questions"]) => pack && change({ ...pack, questions });
  return (
    <fieldset>
      <legend>Client questions</legend>
      <button type="button" disabled={busy} onClick={(e) => void generate(e.currentTarget)}>
        {busy ? "Writing questions…" : pack ? "Write them again" : "Generate questions"}
      </button>
      <p>In live mode, this sends the client’s request to Groq, or Cloudflare if Groq fails.</p>
      {error && <p role="alert">{error}</p>}
      {pack && (
        <>
          <p>
            {pack.source === "ai" ? "AI draft." : "Demo mode: standard questions, not AI."} Edit
            before you create the link.
          </p>
          {pack.questions.map((q, i) => (
            <div className="row" key={q.id}>
              <input
                style={{ flex: 1 }}
                aria-label={"Question " + (i + 1)}
                value={q.label}
                maxLength={200}
                onChange={(e) =>
                  set(pack.questions.map((x) => (x.id === q.id ? { ...x, label: e.target.value } : x)))
                }
              />
              <button type="button" onClick={() => set(pack.questions.filter((x) => x.id !== q.id))}>
                Remove
              </button>
            </div>
          ))}
          <button
            type="button"
            disabled={pack.questions.length >= 20}
            onClick={() =>
              set([...pack.questions, { id: "own" + Date.now(), label: "", options: [], when: "" }])
            }
          >
            Add question
          </button>
        </>
      )}
    </fieldset>
  );
}
