/**
 * Shared feedback primitives for the mobile admin panel (specs/007-admin).
 *
 * Kept framework-free so the queueing/locking rules stay unit-testable in the
 * node environment; the visual part lives in `shared/ui/AdminFeedback.tsx`.
 */

export type ToastKind = "success" | "error" | "info";

export interface ToastItem {
  id: number;
  message: string;
  kind: ToastKind;
}

/** Wait a beat before dimming the screen, so instant actions do not flicker. */
export const BUSY_OVERLAY_DELAY_MS = 180;

/** More than this and the snackbar stack covers the whole phone screen. */
export const TOAST_MAX_VISIBLE = 3;

const TOAST_DURATION_MS: Record<ToastKind, number> = {
  success: 4000,
  error: 6500,
  info: 4500,
};

export function toastDurationMs(kind: ToastKind): number {
  return TOAST_DURATION_MS[kind];
}

/** Human-readable Ukrainian text for anything a failed request may throw. */
export function actionErrorMessage(error: unknown, fallback: string): string {
  if (typeof error === "string" && error.trim()) {
    return error === "UNAUTHORIZED" ? "Сесія завершилася. Увійдіть ще раз." : error;
  }
  if (error instanceof Error && error.message.trim()) {
    return error.message === "UNAUTHORIZED"
      ? "Сесія завершилася. Увійдіть ще раз."
      : error.message;
  }
  return fallback;
}

/** Append a snackbar and keep only the freshest few visible. */
export function appendToast(toasts: readonly ToastItem[], toast: ToastItem): ToastItem[] {
  const next = [...toasts, toast];
  return next.length > TOAST_MAX_VISIBLE ? next.slice(-TOAST_MAX_VISIBLE) : next;
}

/**
 * Single-flight gate: the first caller wins, everyone else is ignored while the
 * operation is in flight. Prevents double taps before React re-renders.
 */
export class OperationLock {
  private locked = false;

  get isLocked(): boolean {
    return this.locked;
  }

  tryAcquire(): boolean {
    if (this.locked) return false;
    this.locked = true;
    return true;
  }

  release(): void {
    this.locked = false;
  }
}
