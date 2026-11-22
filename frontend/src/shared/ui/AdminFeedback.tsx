"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { AlertTriangle, CheckCircle2, Info, Loader2, X } from "lucide-react";

import {
  actionErrorMessage,
  appendToast,
  BUSY_OVERLAY_DELAY_MS,
  OperationLock,
  toastDurationMs,
  type ToastItem,
  type ToastKind,
} from "@/shared/lib/feedback";

export interface AdminRunOptions {
  /** Snackbar text on success. */
  success?: string;
  /** Fallback text when the failure has no readable message. */
  errorFallback?: string;
}

export type AdminRunResult<T> =
  | { ok: true; value: T }
  | { ok: false; error: string };

interface AdminFeedbackContextValue {
  /** True while an operation is in flight (screen is blocked). */
  busy: boolean;
  busyMessage: string | null;
  notify: (message: string, kind?: ToastKind) => void;
  /** Run a single admin mutation with a blocking indicator and a snackbar. */
  run: <T>(
    message: string,
    action: () => Promise<T>,
    options?: AdminRunOptions
  ) => Promise<AdminRunResult<T>>;
  /** Update the blocking message while a longer operation makes progress. */
  updateBusy: (message: string) => void;
}

const AdminFeedbackContext = createContext<AdminFeedbackContextValue | null>(
  null
);

export function useAdminFeedback(): AdminFeedbackContextValue {
  const value = useContext(AdminFeedbackContext);
  if (!value) {
    throw new Error("useAdminFeedback must be used inside <AdminFeedbackProvider>");
  }
  return value;
}

const TOAST_ICONS: Record<ToastKind, React.ReactNode> = {
  success: <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />,
  error: <AlertTriangle className="h-4 w-4 shrink-0 text-rose-300" />,
  info: <Info className="h-4 w-4 shrink-0 text-accent" />,
};

interface AdminFeedbackProviderProps {
  children: React.ReactNode;
  /** Tailwind bottom-* class: raise the snackbar above sticky action bars. */
  toastOffsetClass?: string;
}

export function AdminFeedbackProvider({
  children,
  toastOffsetClass = "bottom-[76px]",
}: AdminFeedbackProviderProps) {
  const lockRef = useRef(new OperationLock());
  const [busyMessage, setBusyMessage] = useState<string | null>(null);
  const [showBusyVisual, setShowBusyVisual] = useState(false);
  const busyDelayRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const nextToastId = useRef(1);
  const toastTimers = useRef(new Map<number, ReturnType<typeof setTimeout>>());

  useEffect(() => {
    const timers = toastTimers.current;
    return () => {
      if (busyDelayRef.current) clearTimeout(busyDelayRef.current);
      timers.forEach((timer) => clearTimeout(timer));
      timers.clear();
    };
  }, []);

  // Keep the page from scrolling behind the blocking overlay.
  useEffect(() => {
    if (busyMessage === null) return;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previous;
    };
  }, [busyMessage]);

  const dismissToast = useCallback((id: number) => {
    const timer = toastTimers.current.get(id);
    if (timer) {
      clearTimeout(timer);
      toastTimers.current.delete(id);
    }
    setToasts((prev) => prev.filter((toast) => toast.id !== id));
  }, []);

  const notify = useCallback((message: string, kind: ToastKind = "info") => {
    const text = message.trim();
    if (!text) return;
    const id = nextToastId.current;
    nextToastId.current += 1;
    setToasts((prev) => appendToast(prev, { id, message: text, kind }));
    const timer = setTimeout(() => {
      setToasts((prev) => prev.filter((toast) => toast.id !== id));
      toastTimers.current.delete(id);
    }, toastDurationMs(kind));
    toastTimers.current.set(id, timer);
  }, []);

  const updateBusy = useCallback((message: string) => {
    setBusyMessage((prev) => (prev === null ? prev : message));
  }, []);

  const run = useCallback(
    async <T,>(
      message: string,
      action: () => Promise<T>,
      options: AdminRunOptions = {}
    ): Promise<AdminRunResult<T>> => {
      if (!lockRef.current.tryAcquire()) {
        // A tap landed while the previous request is still in flight: ignore it.
        return { ok: false, error: "Дія вже виконується" };
      }

      setBusyMessage(message);
      busyDelayRef.current = setTimeout(() => {
        setShowBusyVisual(true);
      }, BUSY_OVERLAY_DELAY_MS);

      try {
        const value = await action();
        if (options.success) notify(options.success, "success");
        return { ok: true, value };
      } catch (error) {
        const text = actionErrorMessage(
          error,
          options.errorFallback ?? "Не вдалося виконати дію"
        );
        notify(text, "error");
        return { ok: false, error: text };
      } finally {
        if (busyDelayRef.current) {
          clearTimeout(busyDelayRef.current);
          busyDelayRef.current = null;
        }
        lockRef.current.release();
        setShowBusyVisual(false);
        setBusyMessage(null);
      }
    },
    [notify]
  );

  const value = useMemo<AdminFeedbackContextValue>(
    () => ({
      busy: busyMessage !== null,
      busyMessage,
      notify,
      run,
      updateBusy,
    }),
    [busyMessage, notify, run, updateBusy]
  );

  return (
    <AdminFeedbackContext.Provider value={value}>
      <div
        inert={busyMessage !== null ? true : undefined}
        aria-busy={busyMessage !== null ? true : undefined}
      >
        {children}
      </div>

      {/* Blocks every tap under it, even before the visuals fade in. */}
      {busyMessage !== null && (
        <div
          className="fixed inset-0 z-[100] flex items-center justify-center px-6"
          role="alertdialog"
          aria-modal="true"
          aria-label="Виконується операція"
        >
          <div
            className={`absolute inset-0 bg-ink/30 backdrop-blur-[2px] transition-opacity duration-200 ${
              showBusyVisual ? "opacity-100" : "opacity-0"
            }`}
          />
          <div
            role="status"
            aria-live="assertive"
            className={`relative w-full max-w-[268px] rounded-3xl border border-line bg-white px-5 py-6 text-center shadow-pop transition-all duration-200 ${
              showBusyVisual
                ? "translate-y-0 scale-100 opacity-100"
                : "translate-y-1 scale-95 opacity-0"
            }`}
          >
            <span className="mx-auto grid h-12 w-12 place-items-center rounded-full bg-accent-soft text-rose-deep">
              <Loader2 className="h-6 w-6 animate-spin" />
            </span>
            <p className="mt-3 font-display text-sm font-bold text-ink">
              {busyMessage}
            </p>
            <p className="mt-1 text-[11px] leading-snug text-muted">
              Зачекайте, будь ласка, і не натискайте ще раз
            </p>
          </div>
        </div>
      )}

      {/* Snackbar sits above the sticky action bar / bottom navigation. */}
      <div
        aria-live="polite"
        className={`pointer-events-none fixed left-1/2 z-[110] flex w-[calc(100%-2rem)] max-w-md -translate-x-1/2 flex-col gap-2 ${toastOffsetClass}`}
      >
        {toasts.map((toast) => (
          <div
            key={toast.id}
            role="status"
            className="admin-toast pointer-events-auto flex items-start gap-2.5 rounded-2xl bg-ink px-3.5 py-3 text-white shadow-pop"
          >
            <span className="mt-0.5">{TOAST_ICONS[toast.kind]}</span>
            <p className="flex-1 text-xs font-semibold leading-snug">
              {toast.message}
            </p>
            <button
              type="button"
              onClick={() => dismissToast(toast.id)}
              aria-label="Закрити сповіщення"
              className="-mr-1 -mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full text-white/60 transition hover:text-white"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        ))}
      </div>
    </AdminFeedbackContext.Provider>
  );
}
