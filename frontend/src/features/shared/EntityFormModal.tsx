// EntityFormModal.tsx - Renders reusable create and edit modal forms preserving values on error.
"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Modal } from "@/components/feedback/Modal";
import { ErrorBanner } from "@/components/feedback/Feedback";
import { FormField } from "@/components/forms/FormField";
import { Button } from "@/components/ui/Button";
import { DatePicker, Input, Select, Textarea } from "@/components/ui/Controls";
import { ApiError, fieldErrorText, toApiError } from "@/lib/api/client";

export interface FieldSpec {
  name: string;
  label: string;
  type: "text" | "number" | "email" | "date" | "select" | "textarea" | "checkbox";
  required?: boolean;
  helper?: string;
  placeholder?: string;
  step?: string;
  options?: { value: string; label: string }[];
  fullWidth?: boolean;
}

interface EntityFormModalProps {
  open: boolean;
  title: string;
  description?: string;
  submitLabel: string;
  fields: FieldSpec[];
  initialValues: Record<string, string | boolean>;
  onClose: () => void;
  onSubmit: (values: Record<string, string | boolean>) => Promise<void>;
  size?: "md" | "lg";
}

export function EntityFormModal({
  open,
  title,
  description,
  submitLabel,
  fields,
  initialValues,
  onClose,
  onSubmit,
  size = "md",
}: EntityFormModalProps) {
  const [values, setValues] = useState<Record<string, string | boolean>>(initialValues);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    if (open) {
      setValues(initialValues);
      setError(null);
    }
  }, [open, initialValues]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await onSubmit(values);
      onClose();
    } catch (err) {
      setError(toApiError(err, "Could not save changes. Check your connection and retry."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal open={open} title={title} description={description} onClose={onClose} size={size}>
      <form onSubmit={(e) => void handleSubmit(e)} className="flex flex-col gap-4">
        <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
          {fields.map((field) => {
            const val = values[field.name];
            const err = fieldErrorText(error, field.name);
            const span = field.fullWidth || field.type === "textarea" ? "sm:col-span-2" : "";
            if (field.type === "checkbox") {
              return (
                <label key={field.name} className={`flex items-center gap-2 pt-2 text-sm text-ink ${span}`}>
                  <input
                    type="checkbox"
                    checked={Boolean(val)}
                    onChange={(e) => setValues((prev) => ({ ...prev, [field.name]: e.target.checked }))}
                    className="h-4 w-4 rounded border-control text-accent focus:ring-accent"
                  />
                  <span>{field.label}</span>
                </label>
              );
            }
            return (
              <div key={field.name} className={span}>
                <FormField id={`modal-${field.name}`} label={field.label} required={field.required} helper={field.helper} error={err}>
                  {field.type === "select" ? (
                    <Select
                      id={`modal-${field.name}`}
                      required={field.required}
                      value={String(val ?? "")}
                      onChange={(e) => setValues((prev) => ({ ...prev, [field.name]: e.target.value }))}
                    >
                      {!field.required ? <option value="">— Select —</option> : null}
                      {field.required ? <option value="">Select {field.label.toLowerCase()}</option> : null}
                      {(field.options ?? []).map((opt) => (
                        <option key={opt.value} value={opt.value}>
                          {opt.label}
                        </option>
                      ))}
                    </Select>
                  ) : field.type === "date" ? (
                    <DatePicker
                      id={`modal-${field.name}`}
                      required={field.required}
                      value={String(val ?? "")}
                      onChange={(e) => setValues((prev) => ({ ...prev, [field.name]: e.target.value }))}
                    />
                  ) : field.type === "textarea" ? (
                    <Textarea
                      id={`modal-${field.name}`}
                      required={field.required}
                      placeholder={field.placeholder}
                      value={String(val ?? "")}
                      onChange={(e) => setValues((prev) => ({ ...prev, [field.name]: e.target.value }))}
                    />
                  ) : (
                    <Input
                      id={`modal-${field.name}`}
                      type={field.type}
                      step={field.step}
                      required={field.required}
                      placeholder={field.placeholder}
                      value={String(val ?? "")}
                      onChange={(e) => setValues((prev) => ({ ...prev, [field.name]: e.target.value }))}
                    />
                  )}
                </FormField>
              </div>
            );
          })}
        </div>

        {error ? <ErrorBanner error={error} /> : null}

        <div className="flex justify-end gap-2 border-t border-line pt-4">
          <Button variant="secondary" onClick={onClose} disabled={busy}>
            Cancel
          </Button>
          <Button type="submit" variant="primary" busy={busy}>
            {busy ? "Saving..." : submitLabel}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
