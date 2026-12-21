import { useState } from "react";
import { copyText } from "../../utils/clipboard";
export default function CopyButton({
  label,
  text,
}: {
  label: string;
  text: string;
}) {
  const [result, setResult] = useState<{ text: string; ok: boolean }>();
  return (
    <div className="copy">
      <button
        onClick={async () => {
          try {
            await copyText(text);
            setResult({ text, ok: true });
          } catch {
            setResult({ text, ok: false });
          }
        }}
      >
        {label}
      </button>
      {result?.text === text &&
        (result.ok ? (
          <small role="status">Copied</small>
        ) : (
          <div role="alert">
            Clipboard unavailable. Select the text and copy manually.
            <textarea
              aria-label="Manual copy"
              readOnly
              value={text}
              onFocus={(e) => e.target.select()}
            />
          </div>
        ))}
    </div>
  );
}
