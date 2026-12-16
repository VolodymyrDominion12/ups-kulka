"use client";

import { useEffect } from "react";

import { ATTRIBUTION_STORAGE_KEY, attributionFromUrl } from "@/shared/lib/utm";

/** Remembers the first visit's ad marks for this browser tab session. */
export function UtmCapture() {
  useEffect(() => {
    try {
      if (window.sessionStorage.getItem(ATTRIBUTION_STORAGE_KEY)) return;
      const attribution = attributionFromUrl(new URL(window.location.href));
      if (attribution) {
        window.sessionStorage.setItem(ATTRIBUTION_STORAGE_KEY, JSON.stringify(attribution));
      }
    } catch {
      // Storage blocked: the order is placed without attribution.
    }
  }, []);
  return null;
}
