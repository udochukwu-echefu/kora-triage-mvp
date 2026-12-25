import { cn } from "../../lib/utils";

export function Card({ className, ...props }) {
  return <section className={cn("rounded-[18px] border border-line bg-paper shadow-[0_1px_0_oklch(22%_0.018_68_/_0.05)]", className)} {...props} />;
}
