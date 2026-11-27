import { Paper, type PaperProps } from "@mantine/core";
import { forwardRef, type MouseEvent } from "react";

interface ClickablePaperProps
  extends Omit<PaperProps, "style">,
    React.ComponentPropsWithoutRef<"div"> {
  /** Reflects the current selection state (aria-pressed). */
  selected?: boolean;
}

/**
 * A Paper that acts as a button: keyboard focus + Enter/Space activation,
 * so clickable cards don't lose keyboard accessibility.
 */
export const ClickablePaper = forwardRef<HTMLDivElement, ClickablePaperProps>(
  function ClickablePaper(
    { selected, onClick, onKeyDown, style, ...rest },
    ref
  ) {
    return (
      <Paper
        ref={ref}
        role="button"
        tabIndex={0}
        aria-pressed={selected}
        onClick={onClick}
        onKeyDown={(event) => {
          onKeyDown?.(event);
          if (event.defaultPrevented) return;
          if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            onClick?.(event as unknown as MouseEvent<HTMLDivElement>);
          }
        }}
        style={{ cursor: "pointer", ...(typeof style === "object" ? style : {}) }}
        {...rest}
      />
    );
  }
);