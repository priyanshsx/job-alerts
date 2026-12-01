// Buttons: primary (teal), secondary (white with border) and link-style.
type Variant = "primary" | "secondary" | "ghost";

const STYLES: Record<Variant, string> = {
  primary: "bg-accent text-white hover:bg-accent-dark border border-accent",
  secondary: "bg-white text-ink border border-line hover:bg-soft",
  ghost: "bg-transparent text-muted hover:text-ink border border-transparent px-1",
};

export function Button({ variant = "secondary", className = "", ...props }:
  React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return (
    <button {...props}
      className={`inline-flex h-9 items-center justify-center gap-1.5 rounded-lg px-3.5 text-sm font-medium
        transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${STYLES[variant]} ${className}`} />
  );
}

export function LinkButton({ href, children, className = "" }:
  { href: string; children: React.ReactNode; className?: string }) {
  return (
    <a href={href} target="_blank" rel="noreferrer"
      className={`inline-flex h-9 items-center justify-center rounded-lg border border-line bg-white px-3.5
        text-sm font-medium text-ink no-underline hover:bg-soft ${className}`}>
      {children}
    </a>
  );
}
