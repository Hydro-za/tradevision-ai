import { ButtonHTMLAttributes, ReactNode } from "react";
import clsx from "clsx";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost" | "danger";
  children: ReactNode;
}

export function Button({ variant = "primary", className, children, ...props }: ButtonProps) {
  return (
    <button
      className={clsx(
        "inline-flex items-center justify-center gap-2 rounded-md px-4 py-2.5 text-sm font-medium transition-colors duration-150 disabled:opacity-50 disabled:cursor-not-allowed focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gold",
        variant === "primary" && "bg-gold text-background hover:bg-gold-light",
        variant === "secondary" && "bg-surfaceMuted text-white border border-border hover:border-gold/50",
        variant === "ghost" && "text-white/70 hover:text-white hover:bg-surfaceMuted",
        variant === "danger" && "bg-sell/10 text-sell border border-sell/30 hover:bg-sell/20",
        className
      )}
      {...props}
    >
      {children}
    </button>
  );
}
