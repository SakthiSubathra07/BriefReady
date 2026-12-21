export default function ConflictCard({ reason }: { reason: string }) {
  return (
    <p className="conflict">
      <b>Contradiction</b> · {reason}
    </p>
  );
}
