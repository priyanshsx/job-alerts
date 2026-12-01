// Labelled text inputs.
export function Field({ label, hint, ...props }:
  React.InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string }) {
  return (
    <label className="flex flex-col gap-1 text-sm">
      <span className="text-ink" title={hint}>{label}</span>
      <input {...props}
        className="h-10 rounded-lg border border-line bg-white px-3 text-sm outline-none focus:border-accent" />
    </label>
  );
}
