import { useId, useRef, type ComponentProps, type ReactNode } from "react";
import { X } from "lucide-react";

export function Button({
  variant = "secondary",
  className = "",
  type = "button",
  ...props
}: ComponentProps<"button"> & { variant?: "primary" | "secondary" | "quiet" }) {
  return (
    <button type={type} className={`${variant} ${className}`} {...props} />
  );
}
export function TextArea({
  id,
  label,
  action,
  error,
  ...props
}: ComponentProps<"textarea"> & {
  id: string;
  label: ReactNode;
  action?: ReactNode;
  error?: string;
}) {
  return (
    <>
      <div className="row">
        <label htmlFor={id}>{label}</label>
        {action}
      </div>
      <textarea
        {...props}
        id={id}
        aria-invalid={!!error}
        aria-describedby={[props["aria-describedby"], error && id + "-error"]
          .filter(Boolean)
          .join(" ")}
      />
      {error && (
        <p role="alert" id={id + "-error"}>
          {error}
        </p>
      )}
    </>
  );
}
export function InfoDialog({
  title,
  trigger,
  children,
}: {
  title: string;
  trigger: ReactNode;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const id = useId();
  return (
    <>
      <Button
        variant="quiet"
        aria-haspopup="dialog"
        onClick={() => ref.current?.showModal()}
      >
        {trigger}
      </Button>
      <dialog ref={ref} aria-labelledby={id}>
        <div className="row">
          <h2 id={id}>{title}</h2>
          <Button
            variant="quiet"
            aria-label="Close"
            title="Close"
            onClick={() => ref.current?.close()}
          >
            <X />
          </Button>
        </div>
        {children}
      </dialog>
    </>
  );
}
