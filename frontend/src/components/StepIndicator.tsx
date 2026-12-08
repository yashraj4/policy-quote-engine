import { Check } from "lucide-react";

interface StepIndicatorProps {
  currentStep: number;
  steps: string[];
}

export function StepIndicator({ currentStep, steps }: StepIndicatorProps) {
  return (
    <div className="stepper" role="navigation" aria-label="Quote Steps">
      {steps.map((label, index) => {
        const stepNum = index + 1;
        const isDone = stepNum < currentStep;
        const isActive = stepNum === currentStep;
        return (
          <div
            key={label}
            className={`step-item ${isActive ? "active" : ""} ${isDone ? "done" : ""}`}
          >
            <div className="step-circle">
              {isDone ? <Check size={14} strokeWidth={3} /> : stepNum}
            </div>
            <span className="step-label">{label}</span>
          </div>
        );
      })}
    </div>
  );
}
