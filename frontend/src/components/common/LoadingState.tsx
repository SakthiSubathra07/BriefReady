import { LoaderCircle } from "lucide-react";
export default function LoadingState({ text }: { text: string }) {
  return (
    <span role="status">
      <LoaderCircle className="motion-safe:animate-spin" />
      {text}
    </span>
  );
}
