"use client";

import { useState } from "react";
import type { ChatMessage } from "@/lib/types";

interface ChatPanelProps {
  popped: boolean;
  onTogglePop: () => void;
  thread: ChatMessage[];
  onAsk: (question: string) => Promise<void>;
}

function Bubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user";
  return (
    <div
      className={`text-[13.5px] leading-relaxed max-w-[90%] px-3 py-2 ${isUser ? "self-end text-white rounded-[10px_10px_2px_10px]" : "self-start border border-[var(--border)] rounded-[10px_10px_10px_2px]"}`}
      style={{ background: isUser ? "var(--accent)" : "var(--bg)" }}
    >
      {message.content}
    </div>
  );
}

function ChatInput({ onAsk }: { onAsk: (question: string) => Promise<void> }) {
  const [question, setQuestion] = useState("");
  const [sending, setSending] = useState(false);

  async function submit() {
    const trimmed = question.trim();
    if (!trimmed || sending) return;
    setSending(true);
    setQuestion("");
    try {
      await onAsk(trimmed);
    } finally {
      setSending(false);
    }
  }

  return (
    <input
      value={question}
      onChange={(e) => setQuestion(e.target.value)}
      onKeyDown={(e) => {
        if (e.key === "Enter") submit();
      }}
      placeholder="Ask about this report…"
      disabled={sending}
      className="w-full box-border px-2.5 py-2 border border-[var(--border)] rounded-lg font-inherit text-[13px] bg-[var(--bg)] text-[var(--ink)]"
    />
  );
}

export default function ChatPanel({ popped, onTogglePop, thread, onAsk }: ChatPanelProps) {
  if (popped) {
    return (
      <>
        <aside className="w-14 shrink-0 bg-[var(--card)] border-l border-[var(--border)] flex flex-col items-center py-5 gap-3.5">
          <div
            className="text-[12.5px] font-semibold text-[var(--muted)]"
            style={{ writingMode: "vertical-rl" }}
          >
            Ask about this report
          </div>
          <button
            onClick={onTogglePop}
            className="text-white border-none px-1.5 py-2 text-[11px] font-semibold cursor-pointer rounded-[7px]"
            style={{ background: "var(--accent)" }}
          >
            Open
          </button>
        </aside>

        <div className="fixed bottom-5 right-5 w-80 bg-[var(--card)] border border-[var(--border)] rounded-[14px] flex flex-col z-20 shadow-[0_16px_40px_rgba(15,30,32,0.18)]">
          <div className="px-4 py-3.5 border-b border-[var(--border)] flex items-center justify-between">
            <div className="font-bold text-sm">Ask about this report</div>
            <button
              onClick={onTogglePop}
              className="bg-transparent border border-[var(--border)] text-[var(--muted)] text-[11px] font-semibold px-2.5 py-1 rounded-lg cursor-pointer"
            >
              Dock ⤡
            </button>
          </div>
          <div className="px-4 py-3.5 flex flex-col gap-2.5 max-h-[220px] overflow-auto">
            {thread.map((m, i) => (
              <Bubble key={i} message={m} />
            ))}
          </div>
          <div className="px-4 py-3 border-t border-[var(--border)]">
            <ChatInput onAsk={onAsk} />
          </div>
        </div>
      </>
    );
  }

  return (
    <aside className="w-[300px] shrink-0 bg-[var(--card)] border-l border-[var(--border)] flex flex-col">
      <div className="px-[18px] py-4 border-b border-[var(--border)] flex items-center justify-between">
        <div className="font-bold text-[14.5px]">Ask about this report</div>
        <button
          onClick={onTogglePop}
          className="bg-transparent border border-[var(--border)] text-[var(--muted)] text-[11px] font-semibold px-2.5 py-1 rounded-lg cursor-pointer"
        >
          Pop out ⤢
        </button>
      </div>
      <div className="flex-1 px-[18px] py-4 flex flex-col gap-3 overflow-auto">
        {thread.length === 0 && (
          <div className="text-[13px] text-[var(--muted)]">Ask a question about the claims, evidence, or limitations above.</div>
        )}
        {thread.map((m, i) => (
          <Bubble key={i} message={m} />
        ))}
      </div>
      <div className="px-[18px] py-3.5 border-t border-[var(--border)]">
        <ChatInput onAsk={onAsk} />
      </div>
    </aside>
  );
}
