import { describe, expect, it } from "vitest";

import {
  actionErrorMessage,
  appendToast,
  OperationLock,
  TOAST_MAX_VISIBLE,
  toastDurationMs,
  type ToastItem,
} from "../feedback";

const toast = (id: number): ToastItem => ({ id, message: `t${id}`, kind: "info" });

describe("actionErrorMessage", () => {
  it("prefers the Error message", () => {
    expect(actionErrorMessage(new Error("Не вдалося зберегти"), "fallback")).toBe(
      "Не вдалося зберегти"
    );
  });

  it("explains an expired admin session instead of showing the raw code", () => {
    expect(actionErrorMessage(new Error("UNAUTHORIZED"), "fallback")).toBe(
      "Сесія завершилася. Увійдіть ще раз."
    );
    expect(actionErrorMessage("UNAUTHORIZED", "fallback")).toBe(
      "Сесія завершилася. Увійдіть ще раз."
    );
  });

  it("falls back for unknown or empty values", () => {
    expect(actionErrorMessage(null, "Не вдалося виконати дію")).toBe(
      "Не вдалося виконати дію"
    );
    expect(actionErrorMessage(new Error("   "), "Не вдалося виконати дію")).toBe(
      "Не вдалося виконати дію"
    );
    expect(actionErrorMessage(42, "Не вдалося виконати дію")).toBe(
      "Не вдалося виконати дію"
    );
  });
});

describe("toast queue", () => {
  it("keeps only the freshest toasts visible", () => {
    let queue: ToastItem[] = [];
    for (let id = 1; id <= TOAST_MAX_VISIBLE + 2; id += 1) {
      queue = appendToast(queue, toast(id));
    }
    expect(queue.map((item) => item.id)).toEqual([3, 4, 5]);
  });

  it("shows errors longer than successes", () => {
    expect(toastDurationMs("error")).toBeGreaterThan(toastDurationMs("success"));
    expect(toastDurationMs("info")).toBeGreaterThan(0);
  });
});

describe("OperationLock", () => {
  it("lets only one operation run at a time", () => {
    const lock = new OperationLock();
    expect(lock.tryAcquire()).toBe(true);
    expect(lock.isLocked).toBe(true);
    expect(lock.tryAcquire()).toBe(false);
    lock.release();
    expect(lock.tryAcquire()).toBe(true);
  });
});
