"use client";

import { useState } from "react";

import { BannersTab } from "./BannersTab";
import { SlidesTab } from "./SlidesTab";

type Section = "slider" | "holidays";

/** «Банери» tab: the evergreen slider (specs/018) and holiday campaigns (specs/017). */
export function HomeBannersTab() {
  const [section, setSection] = useState<Section>("slider");
  const options: { key: Section; label: string }[] = [
    { key: "slider", label: "Слайдер головної" },
    { key: "holidays", label: "Святкові банери" },
  ];

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-1 rounded-full bg-accent-soft/60 p-1" role="tablist">
        {options.map((option) => (
          <button
            key={option.key}
            type="button"
            role="tab"
            aria-selected={section === option.key}
            onClick={() => setSection(option.key)}
            className={`min-h-[40px] rounded-full text-xs font-bold transition ${
              section === option.key ? "bg-white text-rose-deep shadow-sm" : "text-muted"
            }`}
          >
            {option.label}
          </button>
        ))}
      </div>
      {section === "slider" ? <SlidesTab /> : <BannersTab />}
    </div>
  );
}
