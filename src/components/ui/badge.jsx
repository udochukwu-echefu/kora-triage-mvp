import { cva } from "class-variance-authority";
import { cn } from "../../lib/utils";

const badgeVariants = cva(
  "inline-flex h-7 items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 text-xs font-bold tracking-[-0.01em]",
  {
    variants: {
      variant: {
        neutral: "border-line bg-muted-surface text-ink-muted",
        accent: "border-transparent bg-blue text-berry",
        strong: "border-berry bg-berry text-paper",
        outline: "border-line-strong bg-paper text-ink"
      }
    },
    defaultVariants: { variant: "neutral" }
  }
);

export function Badge({ className, variant, ...props }) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}
