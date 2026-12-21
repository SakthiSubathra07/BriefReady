export default function ErrorState({
  message,
  retry,
}: {
  message: string;
  retry?: () => void;
}) {
  return (
    <p role="alert">
      {message} {retry && <button onClick={retry}>Reconnect</button>}
    </p>
  );
}
