import { Checkbox as BaseCheckbox } from "@base-ui/react/checkbox";
import { Select as BaseSelect } from "@base-ui/react/select";
import { Slider as BaseSlider } from "@base-ui/react/slider";
import { Switch as BaseSwitch } from "@base-ui/react/switch";
import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from "react";
import { useId } from "react";
import { CheckIcon, ChevronIcon } from "./icons";

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "quiet" | "text" };

/** Primary is the one accent action per screen; quiet sits on the sleeve or ground; text is a plain link-like action. */
export function Button({ variant = "primary", className = "", type = "button", ...props }: ButtonProps) {
  const look = {
    primary: "h-12 rounded-full bg-accent px-5 font-bold text-on-accent",
    quiet: "h-12 rounded-full bg-raised-strong px-5 font-semibold text-text",
    text: "min-h-11 px-1 font-semibold text-accent",
  }[variant];
  return (
    <button type={type}
      className={`inline-flex items-center justify-center gap-2 text-body disabled:opacity-50 ${look} ${className}`}
      {...props} />
  );
}

export function RoundButton({ label, className = "", ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { label: string }) {
  return (
    <button type="button" aria-label={label}
      className={`inline-flex size-11 shrink-0 items-center justify-center rounded-full disabled:opacity-50 ${className}`}
      {...props} />
  );
}

export function TextField({ label, hint, ...props }: InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string }) {
  const id = useId();
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={id} className="field-label text-secondary font-semibold text-text-muted">{label}</label>
      <input id={id}
        className="field h-12 rounded-row bg-raised px-4 text-body text-text placeholder:text-text-muted"
        {...props} />
      {hint && <p className="m-0 text-secondary text-text-muted">{hint}</p>}
    </div>
  );
}

export function Toggle({ label, checked, onChange }: { label: string; checked: boolean; onChange: (v: boolean) => void }) {
  const id = useId();
  return (
    <div className="flex min-h-12 items-center justify-between gap-4">
      <label htmlFor={id} className="text-body">{label}</label>
      <BaseSwitch.Root id={id} checked={checked} onCheckedChange={onChange}
        className="relative h-8 w-13 shrink-0 rounded-full bg-raised-strong transition-colors data-[checked]:bg-accent">
        <BaseSwitch.Thumb
          className="block size-6 translate-x-1 rounded-full bg-text transition-transform data-[checked]:translate-x-6 data-[checked]:bg-on-accent" />
      </BaseSwitch.Root>
    </div>
  );
}

export function Checkbox({ label, checked, onChange }: { label: string; checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <BaseCheckbox.Root aria-label={label} checked={checked} onCheckedChange={onChange}
      onClick={(event) => event.stopPropagation()}
      className="flex size-11 shrink-0 items-center justify-center rounded-full">
      <span className={`flex size-6 items-center justify-center rounded-md border-2 ${
        checked ? "border-accent bg-accent text-on-accent" : "border-text-muted"
      }`}>
        <BaseCheckbox.Indicator><CheckIcon /></BaseCheckbox.Indicator>
      </span>
    </BaseCheckbox.Root>
  );
}

type Option<T extends string> = { value: T; label: string };

export function Select<T extends string>({ label, value, options, onChange, placeholder = "Choose" }: {
  label: string;
  value: T | null;
  options: Option<T>[];
  onChange: (value: T | null) => void;
  placeholder?: string;
}) {
  return (
    <div className="flex flex-col gap-1.5">
      <BaseSelect.Root items={options} value={value} onValueChange={(v) => onChange(v as T | null)}>
        <BaseSelect.Label className="field-label text-secondary font-semibold text-text-muted">{label}</BaseSelect.Label>
        <BaseSelect.Trigger
          className="field flex h-12 items-center justify-between gap-2 rounded-row bg-raised px-4 text-left text-body text-text">
          <BaseSelect.Value placeholder={placeholder} className="truncate data-[placeholder]:text-text-muted" />
          <BaseSelect.Icon className="text-text-muted"><ChevronIcon /></BaseSelect.Icon>
        </BaseSelect.Trigger>
        <BaseSelect.Portal>
          <BaseSelect.Positioner sideOffset={6} alignItemWithTrigger={false} className="z-50">
            <BaseSelect.Popup
              className="max-h-[min(24rem,var(--available-height))] min-w-[var(--anchor-width)] overflow-y-auto rounded-row bg-raised p-1.5 text-text shadow-float">
              <BaseSelect.List>
                {options.map((option) => (
                  <BaseSelect.Item key={option.value} value={option.value}
                    className="flex min-h-11 cursor-default items-center justify-between gap-3 rounded-xl px-3 text-body outline-none data-[highlighted]:bg-raised-strong">
                    <BaseSelect.ItemText>{option.label}</BaseSelect.ItemText>
                    <BaseSelect.ItemIndicator className="text-accent"><CheckIcon /></BaseSelect.ItemIndicator>
                  </BaseSelect.Item>
                ))}
              </BaseSelect.List>
            </BaseSelect.Popup>
          </BaseSelect.Positioner>
        </BaseSelect.Portal>
      </BaseSelect.Root>
    </div>
  );
}

export function Slider({ label, value, min, max, step, onChange, format }: {
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  onChange: (value: number) => void;
  format: (value: number) => string;
}) {
  return (
    <BaseSlider.Root value={value} min={min} max={max} step={step} onValueChange={(v) => onChange(v as number)}
      className="flex flex-col gap-3">
      <div className="flex justify-between">
        <BaseSlider.Label className="field-label text-secondary font-semibold text-text-muted">{label}</BaseSlider.Label>
        <span className="text-secondary font-semibold">{format(value)}</span>
      </div>
      <BaseSlider.Control className="flex h-11 items-center">
        <BaseSlider.Track className="h-1.5 w-full rounded-full bg-raised-strong">
          <BaseSlider.Indicator className="rounded-full bg-accent" />
          <BaseSlider.Thumb aria-label={label} className="size-6 rounded-full bg-accent" />
        </BaseSlider.Track>
      </BaseSlider.Control>
    </BaseSlider.Root>
  );
}

/** Loading, empty and error states share one quiet block, with the next step as its action. */
export function Notice({ tone = "info", title, children, action }: {
  tone?: "info" | "error" | "busy";
  title: string;
  children?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div role={tone === "error" ? "alert" : "status"} className="flex flex-col gap-2 px-5 py-8">
      <div className="flex items-center gap-3">
        {tone === "busy" && <span aria-hidden="true" className="size-5 animate-spin rounded-full border-2 border-accent border-t-transparent" />}
        <h2 className={`m-0 text-section font-bold ${tone === "error" ? "text-accent" : ""}`}>{title}</h2>
      </div>
      {children && <div className="text-body text-text-muted">{children}</div>}
      {action && <div className="pt-2">{action}</div>}
    </div>
  );
}

export function SectionHeading({ children, aside }: { children: ReactNode; aside?: ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-3 px-5 pt-5 pb-2">
      <h2 className="m-0 text-section font-bold">{children}</h2>
      {aside}
    </div>
  );
}
