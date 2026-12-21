import ReviewControls from "./ReviewControls";
import type { Requirement } from "../../types/project";
import ConflictCard from "./ConflictCard";
import OptionPicker from "./OptionPicker";
export default function RequirementCard({
  item: r,
  active,
  select,
  choice,
  choose,
}: {
  item: Requirement;
  active: boolean;
  select: () => void;
  choice?: string;
  choose: (value: string) => void;
}) {
  return (
    <article
      className={active ? "selected" : ""}
      onClick={(e) => {
        if (!(e.target as HTMLElement).closest("button,fieldset,form"))
          select();
      }}
    >
      <div className="row">
        <h3>
          <button aria-pressed={active} onClick={select}>
            {r.title}
          </button>
        </h3>
        <small className={r.status}>{r.status}</small>
      </div>
      {r.category === "conflict" ? (
        <ConflictCard reason={r.reason} />
      ) : (
        <p>{r.reason}</p>
      )}
      {r.evidence.map((e, i) => (
        <div key={i}>
          <blockquote>“{e.quote}”</blockquote>
          <small className={e.verified ? "verified" : "red"}>
            {e.verified
              ? "Verified quote"
              : "Unverified · manual review needed"}
          </small>
        </div>
      ))}
      {r.status === "unclear" && r.suggestedOptions.length > 0 && (
        <OptionPicker
          options={r.suggestedOptions}
          choice={choice}
          choose={choose}
        />
      )}
      {r.origin === "manual" && <p>{r.value}</p>}
      <ReviewControls item={r} />
    </article>
  );
}
