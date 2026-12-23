import { useState } from "react";
import { useProject, processReply, applyReply } from "../../store/projectStore";
import ProposedUpdate from "./ProposedUpdate";
import EvidenceHighlight from "../analysis/EvidenceHighlight";
export default function ReplyInput() {
  const { project, busy, reply, replyText, server } = useProject();
  const [id, setId] = useState("");
  const [decisions, setDecisions] = useState<Record<string, boolean>>({});
  if (!project) return null;
  const count = Array.from(replyText ?? "").length;
  const tooLong = !!server && count > server.limit;
  const selected =
    reply?.proposals.find((p) => p.id === id) ?? reply?.proposals[0];
  const approved =
    reply?.proposals.filter((p) => decisions[p.id]).map((p) => p.id) ?? [];
  return (
    <section className="reply">
      <h2>Client reply</h2>
      {!reply ? (
        <>
          <label htmlFor="replyText">Paste the client’s response</label>
          <textarea
            id="replyText"
            aria-describedby="reply-limit"
            aria-invalid={tooLong}
            value={replyText ?? ""}
            disabled={!!busy}
            placeholder="Q01: …"
            onChange={(e) => useProject.setState({ replyText: e.target.value })}
          />
          <small id="reply-limit">
            {count} / {server?.limit} characters
          </small>
          {tooLong && <p role="alert">Shorten the reply before matching.</p>}
          <p>
            {server?.mode === "demo"
              ? "The demo server receives your reply and matches numbered answers only. Use sample data and Q IDs."
              : "Replies are processed by the configured inference service through the backend. Remove sensitive details first."}
          </p>
          <button
            className="primary"
            disabled={!!busy || tooLong || !replyText?.trim()}
            onClick={processReply}
          >
            Match reply
          </button>
        </>
      ) : (
        <>
          <p>
            Choose approve or reject for each proposal. Your draft stays
            unchanged until you apply your choices.
          </p>
          {reply.warnings.map((w, i) => (
            <p role="alert" key={i}>
              {w}
            </p>
          ))}
          <div className="workspace">
            <div>
              <aside>
                <h3>Reply evidence</h3>
                <EvidenceHighlight
                  source={reply.source}
                  evidence={selected?.evidence ?? []}
                />
                {reply.unmatchedAnswers.length > 0 && (
                  <>
                    <h3>Unmatched answers</h3>
                    {reply.unmatchedAnswers.map((v, i) => (
                      <blockquote key={i}>{v}</blockquote>
                    ))}
                  </>
                )}
              </aside>
            </div>
            <div>
              <fieldset disabled={!!busy}>
                {reply.proposals.map((p) => (
                  <ProposedUpdate
                    key={p.id}
                    item={project.requirements.find(
                      (r) => r.id === p.requirementId,
                    )!}
                    proposal={p}
                    active={selected === p}
                    select={() => {
                      setId(p.id);
                      if (window.innerWidth <= 760)
                        document
                          .querySelector(".reply aside")
                          ?.scrollIntoView({ block: "center" });
                    }}
                    decision={decisions[p.id]}
                    choose={(value) => {
                      setDecisions({ ...decisions, [p.id]: value });
                      setId(p.id);
                    }}
                  />
                ))}
              </fieldset>
              {!reply.proposals.length && (
                <p>
                  No verified matches. Check the question IDs or rephrase the
                  answer.
                </p>
              )}
              <div className="actions">
                {!!reply.proposals.length && (
                  <button
                    className="primary"
                    disabled={
                      !!busy ||
                      reply.proposals.some((p) => decisions[p.id] === undefined)
                    }
                    onClick={() => applyReply(approved)}
                  >
                    Apply decisions ({approved.length} approved)
                  </button>
                )}
                <button
                  disabled={!!busy}
                  onClick={() =>
                    useProject.setState({ reply: undefined, error: undefined })
                  }
                >
                  Edit reply
                </button>
              </div>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
