import { useState } from "react";
import { ClipboardList, MessageCircleQuestion, Send } from "lucide-react";
import { parseQuestionLimit } from "./questionLimits";

type RequirementQuestion = { id: string; question: string };
type Props = {
  idea: string;
  target: string;
  onApply: (requirements: string) => void;
  disabled?: boolean;
};

const MODEL_URL = (import.meta as ImportMeta & { env: { VITE_ENGINE_URL?: string } }).env.VITE_ENGINE_URL;

function makeInstantQuestions(idea: string, target: string): RequirementQuestion[] {
  const text = idea.toLowerCase();
  const topic = text.includes("shop") || text.includes("store") || text.includes("ecommerce") ? "shop" :
    text.includes("chat") || text.includes("message") ? "chat" :
    text.includes("school") || text.includes("student") || text.includes("learn") || text.includes("course") ? "education" :
    text.includes("booking") || text.includes("appointment") || text.includes("hotel") ? "booking" :
    text.includes("video") || text.includes("music") || text.includes("player") || text.includes("gallery") ? "media" :
    text.includes("game") ? "game" : "general";
  const specific: Record<string, string[]> = {
    shop: ["Which products or product categories should customers see?", "Should customers be able to add items to a cart and save favourites?", "What checkout and payment approach should the app support?", "Do you need order tracking and order history?", "Who will add products and manage stock and prices?"],
    chat: ["Is this one-to-one chat, group chat, or both?", "Should users be able to send images, files, voice notes, or only text?", "Do you need online status, read receipts, and typing indicators?", "How should users find and add contacts?", "Should conversations be private to signed-in users?"],
    education: ["Who will use the app: students, teachers, parents, or all three?", "What subjects, courses, or learning materials should it include?", "Do you need quizzes, assignments, marks, or progress tracking?", "Should lessons and resources work offline?", "Who can create and manage courses or classes?"],
    booking: ["What can users book, and what information must each booking include?", "Should users choose available dates and time slots?", "Do bookings need approval or instant confirmation?", "Should users be able to cancel or reschedule?", "Who manages availability and incoming bookings?"],
    media: ["Which media formats and device folders should the app support?", "Should playback continue in the background?", "Do users need playlists, favourites, and search?", "Should users be able to create, edit, or organise media?", "Which playback controls and display options are essential?"],
    game: ["What is the main game mode and objective?", "Is the game single-player, multiplayer, or both?", "Which controls and difficulty levels do you want?", "Should the game save progress, scores, and unlocked items?", "What visual style and setting should the game use?"],
    general: ["Who is the main audience, and what problem should the app solve?", "What are the three most important features on the first screen?", "Will users need accounts, profiles, or different roles?", "What information should users create, view, edit, or delete?", "Should the app work offline, online, or both?"]
  };
  const common = [
    "Which screens or pages do you need, and what should each one do?",
    "What should happen when a user first opens the app?",
    "Do you need sign-in, and which sign-in methods should be available?",
    "What data should be saved, and should it stay on the device or sync online?",
    "Do you need notifications, reminders, or alerts?",
    "Should there be an admin area to manage users or content?",
    "Which languages should the interface support?",
    "Do you have a preferred visual style, colours, or example design?",
    "Which devices should be supported: Android, iPhone, desktop, or web?",
    "Are there any privacy, safety, or permission requirements?",
    "What should users be able to search, filter, or sort?",
    "What should happen when there is no internet connection?",
    "What would make you consider the first version complete?"
  ];
  const selected = [...specific[topic], ...common];
  const prefix = target === "android" ? "For the Android app, " : target === "web" ? "For the website, " : "";
  return selected.map((question, index) => ({ id: `q${index + 1}`, question: index < 5 && prefix ? prefix + question.charAt(0).toLowerCase() + question.slice(1) : question }));
}

export default function RequirementsInterview({ idea, target, onApply, disabled = false }: Props) {
  const [limit, setLimit] = useState("5");
  const [customLimit, setCustomLimit] = useState("15");
  const [questions, setQuestions] = useState<RequirementQuestion[]>([]);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  async function generateQuestions() {
    if (idea.trim().length < 8) {
      setMessage("Pehle apne app ka idea likhein (kam az kam 8 characters).");
      return;
    }
    const count = parseQuestionLimit(limit, customLimit);
    if (count === null || count < 1 || count > 18) {
      setMessage("Question limit 1 se 18 ke darmiyan rakhein taake tamam sawal foran dikh saken.");
      return;
    }
    setBusy(true);
    setMessage("Questions tayyar ho rahe hain…");
    try {
      if (MODEL_URL) {
        const response = await fetch(`${MODEL_URL.replace(/\/$/, "")}/requirements/questions`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ prompt: idea, target, question_limit: count }),
          signal: AbortSignal.timeout(8000)
        });
        const data = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
        const next = Array.isArray(data.questions) ? data.questions.slice(0, count) : [];
        if (next.length) {
          setQuestions(next);
          setAnswers({});
          setMessage(`${next.length} AI questions ready. Jawabat dein, phir Apply answers dabayein.`);
          return;
        }
      }
      const next = makeInstantQuestions(idea, target).slice(0, count);
      setQuestions(next);
      setAnswers({});
      setMessage(`${next.length} relevant starter questions ready. Note: original AI model is not connected; these are instant rule-based questions, not AI-generated.`);
    } catch {
      const next = makeInstantQuestions(idea, target).slice(0, count);
      setQuestions(next);
      setAnswers({});
      setMessage(`${next.length} starter questions ready. AI connection unavailable, so these are instant rule-based questions — not AI-generated.`);
    } finally {
      setBusy(false);
    }
  }

  function applyAnswers() {
    const filled = questions.map((item, index) => answers[item.id]?.trim() ? `Q${index + 1}: ${item.question}\nAnswer: ${answers[item.id].trim()}` : "").filter(Boolean);
    onApply([idea.trim(), ...filled].filter(Boolean).join("\n\n"));
    setMessage("Aapke answers requirements mein add ho gaye hain.");
  }

  return <section className="requirements-card" aria-label="Project requirements interview">
    <div className="requirements-heading"><span className="requirements-icon"><ClipboardList size={16}/></span><div><strong>Phase 3 · Requirements Interview</strong><small>Is phase mein sirf app ke requirements questions honge — code generate nahi hoga.</small></div></div>
    <div className="requirements-limit">
      <label htmlFor="question-limit">Kitne sawal?</label>
      <select id="question-limit" value={limit} onChange={event => setLimit(event.target.value)}>
        {[3,5,6,7,8,9,10,15,18].map(value => <option key={value} value={value}>{value} questions</option>)}
        <option value="custom">Custom limit</option>
      </select>
      {limit === "custom" && <input aria-label="Custom question limit" type="number" min="1" max="18" value={customLimit} onChange={event => setCustomLimit(event.target.value)} />}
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
