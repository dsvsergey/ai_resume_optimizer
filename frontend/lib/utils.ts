/**
 * Utility function to merge class names conditionally.
 * Simple replacement for clsx/tailwind-merge.
 */
export function cn(
  ...inputs: (string | false | null | undefined)[]
): string {
  return inputs.filter(Boolean).join(" ");
}
