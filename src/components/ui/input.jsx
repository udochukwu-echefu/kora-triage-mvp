import { cn } from "../../lib/utils";

export function Input({ className, type = "text", ...props }) {
  return (
    <input
      type={type}
      className={cn(
        "flex h-11 w-full rounded-[12px] border border-line-strong bg-paper px-3 text-[0.9375rem] text-ink shadow-[0_1px_0_oklch(22%_0.018_68_/_0.05)] outline-none transition-[border-color,box-shadow] placeholder:text-ink-faint hover:border-ink/55 focus-visible:border-ink focus-visible:ring-2 focus-visible:ring-ring disabled:cursor-not-allowed disabled:bg-muted-surface disabled:opacity-60",
        className
      )}
      {...props}
    />
  );
}
