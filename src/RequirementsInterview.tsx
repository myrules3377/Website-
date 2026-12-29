import { useState } from "react";
import { ClipboardList, MessageCircleQuestion, Send } from "lucide-react";

type RequirementQuestion = { id: string; question: string };
type Props = {
  idea: string;
  target: string;
  onApply: (requirements: string) => void;
  disabled?: boolean;
};
const ENGINE = "http://127.0.0.1:8765";

export default function RequirementsInterview({ idea, target, onApply, disabled = false }: Props) {
  const [limit, setLimit] = useState("5");
  const [customLimit, setCustomLimit] = useState("15");
  const [questions, setQuestions] = useState<RequirementQuestion[]>([]);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  async function generateQuestions() {
    if (limit !== "0" && idea.trim().length < 8) {
      setMessage("Pehle apna project idea likhein (kam az kam 8 characters).");
      return;
    }
    const count = limit === "custom" ? Number(customLimit) : Number(limit);
    if (!Number.isSafeInteger(count) || count < 0 || count > 10000) {
      setMessage("Custom limit 0 se 10,000 ke darmiyan honi chahiye.");
      return;
    }
    if (count === 0) {
      setQuestions([]);
      setAnswers({});
      setMessage("Question limit 0 hai — AI koi sawal nahi poochega. Aap seedha project build kar sakte hain.");
      return;
    }
    setBusy(true);
    setMessage("Aapke idea ke mutabiq requirements questions tayyar ho rahe hain…");
    try {
      const response = await fetch(`${ENGINE}/requirements/questions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt: idea, target, question_limit: count }),
        signal: AbortSignal.timeout(250000)
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
      const next = Array.isArray(data.questions) ? data.questions.slice(0, count) : [];
      setQuestions(next);
      setAnswers({});
      setMessage(next.length ? `${next.length} questions ready. Jawabat dein, phir Apply answers dabayein.` : "AI ne koi additional question return nahi kiya. Aap seedha build kar sakte hain.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Questions load nahi ho sake.");
    } finally {
      setBusy(false);
    }
  }

  function applyAnswers() {
    const filled = questions
      .map((item, index) => answers[item.id]?.trim() ? `Q${index + 1}: ${item.question}\nAnswer: ${answers[item.id].trim()}` : "")
      .filter(Boolean);
    onApply([idea.trim(), ...filled].filter(Boolean).join("\n\n"));
    setMessage("Answers main project prompt mein add ho gaye hain. Ab Build project dabayein.");
  }

  return <section className="requirements-card" aria-label="Project requirements interview">
    <div className="requirements-heading"><span className="requirements-icon"><ClipboardList size={16}/></span><div><strong>Customer Requirements Form</strong><small>AI aapke idea ke mutabiq sawal poochega</small></div></div>
    <div className="requirements-limit">
      <label htmlFor="question-limit">Question limit</label>
      <select id="question-limit" value={limit} onChange={event => setLimit(event.target.value)}>
        <option value="0">0 · No questions</option>
        {[5,6,7,8,9,10,15].map(value => <option key={value} value={value}>{value} questions</option>)}
        <option value="custom">Custom limit</option>
      </select>
      {limit === "custom" && <input aria-label="Custom question limit" type="number" min="0" max="10000" value={customLimit} onChange={event => setCustomLimit(event.target.value)} />}
      <button className="subtle-btn" onClick={() => void generateQuestions()} disabled={busy || disabled || !idea.trim()}><MessageCircleQuestion size={14}/>{busy ? "Preparing…" : "Ask questions"}</button>
    </div>
    {questions.length > 0 && <div className="requirements-questions">
      {questions.map((item, index) => <label className="requirement-question" key={item.id}>
        <span>{index + 1}. {item.question}</span>
        <textarea value={answers[item.id] || ""} onChange={event => setAnswers(current => ({ ...current, [item.id]: event.target.value }))} placeholder="Apna jawab likhein…"/>
      </label>)}
      <button className="primary-btn" onClick={applyAnswers}><Send size={14}/> Apply answers</button>
    </div>}
    {message && <p className="requirements-message" role="status">{message}</p>}
  </section>;
}
