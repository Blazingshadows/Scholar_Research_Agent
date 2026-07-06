"use client";

interface HeaderProps {
  theme: "light" | "dark";
  onToggleTheme: () => void;
}

export default function Header({ theme, onToggleTheme }: HeaderProps) {
  return (
    <div className="flex items-center justify-between mb-7">
      <div className="text-xl font-extrabold tracking-tight">Scholar</div>
      <div className="flex items-center gap-3.5">
        <div className="text-[13px] text-[var(--muted)]">Research Paper Skeptic Agent</div>
        <button
          onClick={onToggleTheme}
          title="Toggle theme"
          className="w-8 h-8 rounded-full border border-[var(--border)] bg-[var(--card)] flex items-center justify-center cursor-pointer shrink-0"
        >
          {theme === "light" ? (
            <svg width="15" height="15" viewBox="0 0 14 14">
              <circle cx="7" cy="7" r="3.2" fill="var(--accent)" />
              <g stroke="var(--accent)" strokeWidth="1.3" strokeLinecap="round">
                <line x1="7" y1="0.5" x2="7" y2="2" />
                <line x1="7" y1="12" x2="7" y2="13.5" />
                <line x1="0.5" y1="7" x2="2" y2="7" />
                <line x1="12" y1="7" x2="13.5" y2="7" />
                <line x1="2.4" y1="2.4" x2="3.5" y2="3.5" />
                <line x1="10.5" y1="10.5" x2="11.6" y2="11.6" />
                <line x1="2.4" y1="11.6" x2="3.5" y2="10.5" />
                <line x1="10.5" y1="3.5" x2="11.6" y2="2.4" />
              </g>
            </svg>
          ) : (
            <svg width="15" height="15" viewBox="0 0 14 14">
              <circle cx="7" cy="7" r="5.5" fill="var(--accent)" />
              <circle cx="9.3" cy="5.2" r="4.6" fill="var(--card)" />
            </svg>
          )}
        </button>
      </div>
    </div>
  );
}
