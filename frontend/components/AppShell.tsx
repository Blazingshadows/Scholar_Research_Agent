"use client";

import { useEffect, useState } from "react";
import { analyzePaper, ApiError, askQuestion } from "@/lib/api";
import type { ChatMessage, WorkingMemory } from "@/lib/types";
import ChatPanel from "./ChatPanel";
import Header from "./Header";
import IdleUpload from "./IdleUpload";
import ProcessingView from "./ProcessingView";
import ReadyView from "./ReadyView";
import Toast, { type ToastState } from "./Toast";

type Phase = "idle" | "processing" | "ready";

export default function AppShell() {
  const [phase, setPhase] = useState<Phase>("idle");
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const [chatPopped, setChatPopped] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<WorkingMemory | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [chatThread, setChatThread] = useState<ChatMessage[]>([]);
  const [toast, setToast] = useState<ToastState | null>(null);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  async function handleAnalyze() {
    if (!file) return;
    setPhase("processing");
    setError(null);
    setToast({ type: "processing", message: "Analyzing paper — extracting claims, mapping evidence…" });

    try {
      const data = await analyzePaper(file);
      setResult(data);
      setPhase("ready");
      setToast({ type: "ready", message: "Report ready — condensed view below. Full PDF available." });
      setTimeout(() => setToast((t) => (t?.type === "ready" ? null : t)), 3000);
    } catch (e) {
      setPhase("idle");
      setToast(null);
      setError(e instanceof ApiError ? `Analysis failed (${e.status}): ${e.message}` : "Could not reach the backend.");
    }
  }

  function handleReset() {
    setPhase("idle");
    setFile(null);
    setResult(null);
    setChatThread([]);
    setError(null);
    setToast(null);
  }

  async function handleAsk(question: string) {
    if (!result) return;
    const paperId = result.paper_metadata.paper_id as string;
    setChatThread((t) => [...t, { role: "user", content: question }]);
    try {
      const answer = await askQuestion(paperId, question);
      setChatThread((t) => [...t, { role: "assistant", content: answer.answer }]);
    } catch (e) {
      const message = e instanceof ApiError ? `${e.message}` : "Could not reach the backend.";
      setChatThread((t) => [...t, { role: "assistant", content: `Error: ${message}` }]);
    }
  }

  return (
    <div data-theme={theme} className="min-h-screen bg-[var(--bg)] text-[var(--ink)] flex">
      <main className="flex-1 px-14 py-10 relative min-w-0">
        {toast && <Toast toast={toast} />}
        <Header theme={theme} onToggleTheme={() => setTheme((t) => (t === "light" ? "dark" : "light"))} />

        {error && (
          <div className="mb-4 px-4 py-3 rounded-lg text-sm" style={{ background: "var(--badge-weak-bg)", color: "var(--badge-weak-fg)" }}>
            {error}
          </div>
        )}

        {phase === "idle" && <IdleUpload file={file} onFileSelected={setFile} onAnalyze={handleAnalyze} />}
        {phase === "processing" && <ProcessingView fileName={file?.name ?? "paper.pdf"} />}
        {phase === "ready" && result && <ReadyView data={result} onReset={handleReset} />}
      </main>

      {phase === "ready" && result && (
        <ChatPanel popped={chatPopped} onTogglePop={() => setChatPopped((p) => !p)} thread={chatThread} onAsk={handleAsk} />
      )}
    </div>
  );
}
