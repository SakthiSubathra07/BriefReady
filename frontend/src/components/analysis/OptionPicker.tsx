export default function OptionPicker({
  options,
  choice,
  choose,
}: {
  options: string[];
  choice?: string;
  choose: (value: string) => void;
}) {
  return (
    <fieldset>
      <legend>Suggestions only · tentative selection</legend>
      {options.map((o) => (
        <button
          key={o}
          aria-pressed={choice === o}
          onClick={() => choose(choice === o ? "" : o)}
        >
          {o}
        </button>
      ))}
      <label>
        Custom preference
        <input
          value={options.includes(choice ?? "") ? "" : (choice ?? "")}
          onChange={(e) => choose(e.target.value)}
          placeholder="Your own suggestion"
        />
      </label>
    </fieldset>
  );
}
