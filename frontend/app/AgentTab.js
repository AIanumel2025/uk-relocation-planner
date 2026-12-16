"use client"
import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";

/*
The agent tab: a chat with the relocation agent (POST /api/agent/chat/).
Claude's written answer is shown on the left; the figures beside it come
straight from the calculators (the plan's cost, immigration and key_dates),
never from the model's text.
The conversation id is kept in the browser, so a follow-up question continues
the same conversation and a page refresh reloads it.
*/

const savedConversationKey = "agentConversationId";

const costRows = [
  { label: "Gross home pay", key: "home_pay" },
  { label: "Assignment benefits", key: "benefits" },
  { label: "UK income tax", key: "uk_tax" },
  { label: "Hypothetical Swiss deductions", key: "hypothetical_deductions" },
  { label: "Total employer cost", key: "total_employer_cost" },
  { label: "Multiple of the home pay", key: "multiple_home_pay" },
];

const examples = [
  "A Zurich employee on CHF 180,000 plus a CHF 20,000 bonus moves to London for 2 years, starting 1 March 2027. We are a small sponsor without a licence. Use 1.10 CHF per GBP. What will it cost, and when should we apply?",
  "What are the visa fees for an 18-month assignment?",
  "Why is the employer paying the UK tax?",
];

function formatMoney(value) {
  if (value === undefined || value === null) {
    return "";
  }
  return Number(value).toLocaleString("en-GB", { minimumFractionDigits: 2 });
}

function formatDate(isoDate) {
  return new Date(isoDate + "T00:00:00").toLocaleDateString("en-GB", {
    day: "numeric", month: "long", year: "numeric",
  });
}

// links in the agent's answer (the gov.uk sources) open in a new tab
const markdownComponents = {
  a: ({ href, children }) => (
    <a href={href} target="_blank" rel="noopener noreferrer">{children}</a>
  ),
};

function PlanPanel({ plan }) {
  const { cost, immigration, key_dates: keyDates, combined_employer_cost: combined } = plan;
  const warnings = plan.warnings || [];

  if (!cost && !immigration && !keyDates) {
    return null;
  }

  return (
    <aside className="agent-plan">
      <h2>The figures</h2>
      <p className="agent-note">From the planner&apos;s calculators, not written by the agent.</p>

      {warnings.length > 0 && (
        <ul className="agent-warnings">
          {warnings.map((item) => (
            <li key={item.code} className={`agent-warning agent-warning-${item.level}`}>
              <strong>{item.level === "warning" ? "Warning" : "Note"}:</strong> {item.message}{" "}
              <a href={item.source} target="_blank" rel="noopener noreferrer">Source</a>
            </li>
          ))}
        </ul>
      )}

      {combined && (
        <table>
          <tbody>
            <tr><td>Assignment cost</td><td>£{formatMoney(combined.assignment_cost)}</td></tr>
            <tr><td>Immigration fees paid by the employer</td><td>£{formatMoney(combined.immigration_fees_paid_by_employer)}</td></tr>
            <tr className="agent-total"><td>Combined employer cost</td><td>£{formatMoney(combined.total)}</td></tr>
          </tbody>
        </table>
      )}

      {cost && (
        <>
          <h3>Assignment cost (£)</h3>
          <table>
            <thead>
              <tr>
                <th></th>
                {cost.yearly_results.map((_, index) => <th key={index}>Year {index + 1}</th>)}
                <th>Total</th>
              </tr>
            </thead>
            <tbody>
              {costRows.map((row) => (
                <tr key={row.key}>
                  <td>{row.label}</td>
                  {cost.yearly_results.map((year, index) => (
                    <td key={index}>{row.key === "multiple_home_pay" ? year[row.key] : formatMoney(year[row.key])}</td>
                  ))}
                  <td>{row.key === "multiple_home_pay" ? cost.total[row.key] : formatMoney(cost.total[row.key])}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}

      {immigration && (
        <>
          <h3>Immigration fees ({immigration.inputs.months} months)</h3>
          <table>
            <thead>
              <tr><th>Cost</th><th>Paid by</th><th>Amount (£)</th></tr>
            </thead>
            <tbody>
              {immigration.lines.map((line, index) => (
                <tr key={index}>
                  <td><a href={line.source} target="_blank" rel="noopener noreferrer">{line.name}</a></td>
                  <td>{line.payer}</td>
                  <td>{formatMoney(line.amount)}</td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr><td colSpan={2}>Employee total</td><td>{formatMoney(immigration.totals.employee)}</td></tr>
              <tr><td colSpan={2}>Employer total</td><td>{formatMoney(immigration.totals.employer)}</td></tr>
            </tfoot>
          </table>
        </>
      )}

      {keyDates && (
        <>
          <h3>Key dates (start {formatDate(keyDates.start_date)})</h3>
          <ul>
            <li>
              Apply from <strong>{formatDate(keyDates.earliest_visa_application.date)}</strong>{" "}
              <a href={keyDates.earliest_visa_application.source} target="_blank" rel="noopener noreferrer">Source</a>
            </li>
            <li>
              Apply by <strong>{formatDate(keyDates.apply_by_for_typical_decision.date)}</strong> for a typical decision{" "}
              <a href={keyDates.apply_by_for_typical_decision.source} target="_blank" rel="noopener noreferrer">Source</a>
            </li>
          </ul>
        </>
      )}
    </aside>
  );
}

export default function AgentTab() {
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [conversationId, setConversationId] = useState(null);
  const [plan, setPlan] = useState(null);
  const [turns, setTurns] = useState({ used: 0, max: 20 });
  const [waiting, setWaiting] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [error, setError] = useState("");
  const endOfChat = useRef(null);

  // reload the saved conversation, if there is one
  useEffect(() => {
    const savedId = localStorage.getItem(savedConversationKey);
    if (!savedId) {
      return;
    }
    async function reload() {
      try {
        const response = await fetch(`/api/agent/conversations/${savedId}`);
        if (!response.ok) {
          localStorage.removeItem(savedConversationKey); // deleted or unknown
          return;
        }
        const body = await response.json();
        setConversationId(body.conversation_id);
        setMessages(body.messages);
        setPlan(body.plan);
        setTurns({ used: body.turns, max: body.max_turns });
      } catch {
        setError("Can not reach the server");
      }
    }
    reload();
  }, []);

  // a counter while the agent works, since a full plan can take a minute
  useEffect(() => {
    if (!waiting) {
      return;
    }
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, [waiting]);

  useEffect(() => {
    endOfChat.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [messages, waiting]);

  async function send(text) {
    const message = text.trim();
    if (!message || waiting) {
      return;
    }
    setError("");
    setSeconds(0);
    setWaiting(true);
    setQuestion("");
    setMessages((current) => [...current, { role: "user", text: message }]);

    try {
      const response = await fetch("/api/agent/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: message, conversation_id: conversationId }),
      });
      const body = await response.json();

      if (!response.ok) {
        if (response.status === 404) {
          // the saved conversation is gone: start afresh, keeping the question
          startNewConversation();
          setQuestion(message);
          setError("That conversation is no longer saved, so a new one has been started. Send your question again.");
        } else {
          // take the question back out, so it can be sent again
          setMessages((current) => current.slice(0, -1));
          setQuestion(message);
          setError(body.error);
        }
      } else {
        setMessages((current) => [...current, { role: "agent", text: body.answer, status: body.status }]);
        setPlan(body);
        setConversationId(body.conversation_id);
        setTurns({ used: body.turns, max: body.max_turns });
        localStorage.setItem(savedConversationKey, body.conversation_id);
      }
    } catch {
      setMessages((current) => current.slice(0, -1));
      setQuestion(message);
      setError("Can not reach the server");
    } finally {
      setWaiting(false);
    }
  }

  function startNewConversation() {
    localStorage.removeItem(savedConversationKey);
    setConversationId(null);
    setMessages([]);
    setPlan(null);
    setTurns({ used: 0, max: 20 });
    setError("");
  }

  function onKeyDown(event) {
    // Enter sends, Shift+Enter starts a new line
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      send(question);
    }
  }

  const full = turns.used >= turns.max;

  return (
    <div className="agent-tab">
      <div className="agent-chat">
        <div className="agent-header">
          <span className="agent-note">
            {conversationId ? `Question ${turns.used} of ${turns.max} in this conversation` : "Ask about the cost or the immigration steps of an assignment."}
          </span>
          {conversationId && (
            <button onClick={startNewConversation} disabled={waiting}>New conversation</button>
          )}
        </div>

        {messages.length === 0 && !waiting && (
          <div className="agent-examples">
            <p>Try one of these:</p>
            {examples.map((example) => (
              <button key={example} className="agent-example" onClick={() => send(example)}>{example}</button>
            ))}
          </div>
        )}

        <div className="agent-messages">
          {messages.map((message, index) => (
            <div key={index} className={message.role === "user" ? "agent-message agent-user" : "agent-message agent-reply"}>
              {message.role === "user"
                ? <p>{message.text}</p>
                : <ReactMarkdown components={markdownComponents}>{message.text}</ReactMarkdown>}
            </div>
          ))}
          {waiting && (
            <div className="agent-message agent-reply agent-waiting">
              Working on it… {seconds}s
              {seconds >= 10 && <span className="agent-note"> (a full plan can take up to a minute)</span>}
            </div>
          )}
          <div ref={endOfChat} />
        </div>

        {plan?.status === "needs_input" && plan.missing_inputs.length > 0 && !waiting && (
          <div className="agent-missing">
            <strong>The agent still needs:</strong>
            <ul>
              {plan.missing_inputs.map((input) => <li key={input}>{input}</li>)}
            </ul>
          </div>
        )}

        {error && <p className="agent-error">{error}</p>}

        {full ? (
          <p>This conversation has reached {turns.max} questions. <button onClick={startNewConversation}>Start a new one</button></p>
        ) : (
          <div className="agent-input">
            <textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={onKeyDown}
              placeholder="Ask a question, e.g. what if the bonus is CHF 40,000?"
              rows={3}
              maxLength={4000}
              disabled={waiting}
            />
            <button onClick={() => send(question)} disabled={waiting || !question.trim()}>Send</button>
          </div>
        )}
        <p className="agent-note">Planning estimates, not tax or legal advice.</p>
      </div>

      {plan && <PlanPanel plan={plan} />}
    </div>
  );
}
