import type {
  ProposedUpdate as Proposal,
  Requirement,
} from "../../types/project";
export default function ProposedUpdate({
  proposal: u,
  item,
  decision,
  choose,
  select,
  active,
}: {
  proposal: Proposal;
  item: Requirement;
  decision?: boolean;
  choose: (approved: boolean) => void;
  select: () => void;
  active: boolean;
}) {
  return (
    <article className={active ? "selected" : ""}>
      <div className="row">
        <h3>
          {u.questionId} · {item.title}
        </h3>
        <button onClick={select} aria-pressed={active}>
          Show evidence
        </button>
      </div>
      <div className="comparison">
        <div>
          <b>Before · {item.status}</b>
          <p>{u.previousValue ?? "To be confirmed"}</p>
        </div>
        <div>
          <b>After · {u.proposedStatus}</b>
          <p>{u.proposedValue}</p>
        </div>
      </div>
      {u.evidence.map((e, i) => (
        <blockquote key={i}>
          “{e.quote}” · {e.verified ? "Verified quote" : "Unverified"}
        </blockquote>
      ))}
      <p>{u.reason}</p>
      {u.proposedStatus === "unclear" && (
        <p className="conflict">This decision stays open even if approved.</p>
      )}
      <div
        className="actions"
        role="group"
        aria-label={"Decision for " + u.questionId}
      >
        <button aria-pressed={decision === true} onClick={() => choose(true)}>
          Approve
        </button>
        <button aria-pressed={decision === false} onClick={() => choose(false)}>
          Reject
        </button>
        <small>
          {decision === undefined
            ? "Awaiting review"
            : decision
              ? "Approval selected"
              : "Rejection selected"}
        </small>
      </div>
    </article>
  );
}
