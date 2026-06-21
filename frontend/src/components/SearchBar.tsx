"use client";

type SearchBarProps = {
  value: string;
  onChange: (value: string) => void;
  onSubmit: (value: string) => void;
  compact?: boolean;
  disabled?: boolean;
  placeholder?: string;
};

export function SearchBar({
  value,
  onChange,
  onSubmit,
  compact = false,
  disabled = false,
  placeholder = "Research anything from the last 30 days…",
}: SearchBarProps) {
  function handleSubmit() {
    const trimmed = value.trim();
    if (!trimmed || disabled) return;
    onSubmit(trimmed);
  }

  return (
    <div className={compact ? "w-full max-w-3xl mx-auto" : "w-full max-w-2xl mx-auto"}>
      <div
        className={`flex items-center gap-3 rounded-2xl border border-[var(--border)] bg-[var(--surface)] px-4 ${
          compact ? "py-2.5" : "py-4 shadow-[0_0_40px_rgba(99,102,241,0.08)] focus-within:border-[var(--accent)]"
        }`}
      >
        <input
          className="flex-1 bg-transparent outline-none text-base md:text-lg"
          value={value}
          disabled={disabled}
          placeholder={placeholder}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
        />
        <button
          type="button"
          disabled={disabled}
          onClick={handleSubmit}
          className="rounded-xl bg-[var(--accent)] px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
        >
          Search
        </button>
      </div>
    </div>
  );
}
