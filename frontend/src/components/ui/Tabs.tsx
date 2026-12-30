// Tabs.tsx - Renders accessible horizontal underline tabs with subtle active transition.
"use client";

export interface TabOption<T extends string = string> {
  id: T;
  label: string;
  count?: number;
}

interface TabsProps<T extends string> {
  tabs: TabOption<T>[];
  activeTab: T;
  onChange: (id: T) => void;
  ariaLabel?: string;
}

export function Tabs<T extends string>({ tabs, activeTab, onChange, ariaLabel = "Sections" }: TabsProps<T>) {
  return (
    <div role="tablist" aria-label={ariaLabel} className="flex gap-1 overflow-x-auto border-b border-line">
      {tabs.map((tab) => {
        const selected = tab.id === activeTab;
        return (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={selected}
            onClick={() => onChange(tab.id)}
            className={`relative inline-flex min-h-[40px] items-center gap-2 px-3 text-sm font-medium whitespace-nowrap transition-colors duration-150 ${
              selected
                ? "text-accent"
                : "text-muted hover:text-ink"
            }`}
          >
            <span>{tab.label}</span>
            {tab.count !== undefined ? (
              <span className={`rounded-[6px] px-1.5 py-0.5 text-[11px] tabular-nums ${selected ? "bg-accent-soft text-accent" : "bg-subtle text-muted"}`}>
                {tab.count}
              </span>
            ) : null}
            {selected ? (
              <span className="absolute inset-x-0 bottom-0 h-[2px] bg-accent transition-all duration-150" aria-hidden="true" />
            ) : null}
          </button>
        );
      })}
    </div>
  );
}
