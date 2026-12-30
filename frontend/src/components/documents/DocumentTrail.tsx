// DocumentTrail.tsx - Displays linked ERP workflow progression steps from actual API states.
export type TrailState = "done" | "partial" | "current" | "pending";

export interface TrailStep {
  label: string;
  detail?: string;
  state: TrailState;
}

const STEP_CLASSES: Record<TrailState, string> = {
  done: "border-success/40 bg-success-soft text-success",
  partial: "border-warning/40 bg-warning-soft text-warning",
  current: "border-accent/50 bg-accent-soft text-accent font-medium",
  pending: "border-line bg-subtle/60 text-muted",
};

export function DocumentTrail({ steps }: { steps: TrailStep[] }) {
  return (
    <nav aria-label="Document timeline" className="overflow-x-auto">
      <ol className="flex min-w-max items-center gap-2 py-1">
        {steps.map((step, index) => (
          <li key={`${step.label}-${index}`} className="flex items-center gap-2">
            <span className={`inline-flex items-center gap-1.5 rounded-[6px] border px-2.5 py-1 text-xs ${STEP_CLASSES[step.state]}`}>
              <span>{step.label}</span>
              {step.detail ? <span className="tabular-nums opacity-85">({step.detail})</span> : null}
            </span>
            {index < steps.length - 1 ? <span aria-hidden="true" className="text-muted/60">—</span> : null}
          </li>
        ))}
      </ol>
    </nav>
  );
}
