import { updateDraft } from "../../store/projectStore";
import CopyButton from "./CopyButton";
export default function BriefEditor({ brief }: { brief: string }) {
  const sections = brief.split(/\n\n(?=## )/);
  return (
    <div>
      {sections.map((section, i) => {
        const heading = section.split("\n", 1)[0];
        const title = heading.replace(/^## /, "");
        const body = section.slice(heading.length + 1);
        return (
          <section key={i}>
            <div className="row">
              <h3>{title}</h3>
              <CopyButton label={"Copy " + title} text={section} />
            </div>
            <textarea
              aria-label={title}
              rows={Math.min(12, Math.max(2, body.split("\n").length + 1))}
              value={body}
              onChange={(e) => {
                sections[i] = heading + "\n" + e.target.value;
                updateDraft({ brief: sections.join("\n\n") });
              }}
            />
          </section>
        );
      })}
    </div>
  );
}
