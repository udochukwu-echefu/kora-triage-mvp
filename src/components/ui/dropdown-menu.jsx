import * as DropdownMenuPrimitive from "@radix-ui/react-dropdown-menu";
import { cn } from "../../lib/utils";

export const DropdownMenu = DropdownMenuPrimitive.Root;
export const DropdownMenuTrigger = DropdownMenuPrimitive.Trigger;

export function DropdownMenuLabel({ className, ...props }) {
  return <DropdownMenuPrimitive.Label className={cn("px-3 pb-1.5 pt-2.5 text-xs font-bold uppercase tracking-[0.07em] text-ink-faint", className)} {...props} />;
}

export function DropdownMenuSeparator({ className, ...props }) {
  return <DropdownMenuPrimitive.Separator className={cn("my-1 h-px bg-line", className)} {...props} />;
}

export function DropdownMenuContent({ className, sideOffset = 6, ...props }) {
  return (
    <DropdownMenuPrimitive.Portal>
      <DropdownMenuPrimitive.Content sideOffset={sideOffset} collisionPadding={10} className={cn("z-50 min-w-48 rounded-[16px] border border-line-strong bg-paper p-1.5 shadow-float data-[state=closed]:animate-out data-[state=open]:animate-in", className)} {...props} />
    </DropdownMenuPrimitive.Portal>
  );
}

export function DropdownMenuItem({ className, children, ...props }) {
  return <DropdownMenuPrimitive.Item className={cn("flex min-h-11 cursor-pointer select-none items-center gap-2 rounded-[10px] px-3 py-2.5 text-[14px] font-semibold outline-none data-[disabled]:pointer-events-none data-[highlighted]:bg-selected data-[disabled]:opacity-45", className)} {...props}>{children}</DropdownMenuPrimitive.Item>;
}
