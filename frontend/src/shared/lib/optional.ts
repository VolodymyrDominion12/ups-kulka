/**
 * Optional page sections must not take the whole page down. A product page sells
 * even when the portfolio service is unavailable: the block simply disappears
 * (specs/021-our-works: "if there are no works, the block is not shown").
 */

/** Runs an optional loader, returning `fallback` instead of throwing. */
export async function optional<T>(load: () => Promise<T>, fallback: T): Promise<T> {
  try {
    return await load();
  } catch {
    return fallback;
  }
}
