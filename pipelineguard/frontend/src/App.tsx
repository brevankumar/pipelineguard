
import { useState } from "react";
import "./App.css";

interface RetrievalDetail {
  source: string;
  similarity_score: number | null;
  content: string;
}

interface ChatResponse {
  question: string;
  answer: string;
  sources: string[];
  model: string;
  retrieved_chunks: number;
  retrieval_details: RetrievalDetail[];
}

interface Message {
  role: "user" | "assistant";
  content: string;
  response?: ChatResponse;
}

function App() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [topK, setTopK] = useState(5);
  const [error, setError] = useState("");

  async function sendMessage() {
    const userQuestion = question.trim();

    if (!userQuestion || loading) return;

    setQuestion("");
    setError("");

    setMessages((previous) => [
      ...previous,
      { role: "user", content: userQuestion },
    ]);

    setLoading(true);

    try {
      const apiResponse = await fetch(
        "http://127.0.0.1:8000/api/v1/chat",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            question: userQuestion,
            top_k: topK,
          }),
        }
      );

      if (!apiResponse.ok) {
        const errorData = await apiResponse.json();
        throw new Error(
          errorData.detail || "Unable to process your question."
        );
      }

      const data: ChatResponse = await apiResponse.json();

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: data.answer,
          response: data,
        },
      ]);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to connect to PipelineGuard API."
      );
    } finally {
      setLoading(false);
    }
  }

  function clearChat() {
    setMessages([]);
    setError("");
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">P</div>
          <div>
            <h2>PipelineGuard</h2>
            <span>AI Data Observability</span>
          </div>
        </div>

        <button className="new-chat" onClick={clearChat}>
          + New conversation
        </button>

        <div className="sidebar-section">
          <p>WORKSPACE</p>
          <div className="sidebar-item active">AI Assistant</div>
          <div className="sidebar-item">Knowledge Base</div>
          <div className="sidebar-item">Pipeline Monitoring</div>
          <div className="sidebar-item">Incident Analysis</div>
        </div>

        <div className="sidebar-footer">
          <span className="status-dot"></span>
          Local RAG environment
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <h3>AI Assistant</h3>
            <span>
              Ask questions about your data engineering platform
            </span>
          </div>
          <span className="online-status">
            <span className="status-dot"></span>
            Local environment
          </span>
        </header>

        <section className="chat-area">
          {messages.length === 0 ? (
            <div className="welcome">
              <div className="welcome-icon">✦</div>
              <h1>Welcome to PipelineGuard</h1>
              <p>
                Your AI assistant for data engineering,
                Databricks, pipelines and troubleshooting.
              </p>

              <div className="suggestions">
                {[
                  "Explain Unity Catalog architecture",
                  "How do I troubleshoot Delta Lake failures?",
                  "Explain Spark data skew",
                  "How does PipelineGuard RAG work?",
                ].map((item) => (
                  <button
                    key={item}
                    onClick={() => setQuestion(item)}
                  >
                    {item} →
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="messages">
              {messages.map((message, index) => (
                <div
                  key={index}
                  className={`message ${message.role}`}
                >
                  <div className="avatar">
                    {message.role === "user" ? "U" : "P"}
                  </div>

                  <div className="message-content">
                    <strong>
                      {message.role === "user"
                        ? "You"
                        : "PipelineGuard AI"}
                    </strong>

                    <div className="answer">{message.content}</div>

                    {message.response && (
                      <div className="response-meta">
                        <div className="meta-row">
                          <span>
                            Model: {message.response.model}
                          </span>
                          <span>
                            Retrieved chunks:{" "}
                            {message.response.retrieved_chunks}
                          </span>
                        </div>

                        {message.response.sources.length > 0 && (
                          <details>
                            <summary>
                              Sources (
                              {message.response.sources.length})
                            </summary>
                            <ul>
                              {message.response.sources.map(
                                (source, i) => (
                                  <li key={i}>{source}</li>
                                )
                              )}
                            </ul>
                          </details>
                        )}

                        {message.response.retrieval_details?.length > 0 && (
                          <details>
                            <summary>
                              Retrieved context and similarity
                            </summary>

                            {message.response.retrieval_details.map(
                              (item, i) => (
                                <div className="retrieval-item" key={i}>
                                  <strong>{item.source}</strong>
                                  <span>
                                    Similarity:{" "}
                                    {item.similarity_score == null
                                      ? "N/A"
                                      : item.similarity_score.toFixed(4)}
                                  </span>
                                  <p>{item.content}</p>
                                </div>
                              )
                            )}
                          </details>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              ))}

              {loading && (
                <div className="loading">
                  <div className="avatar">P</div>
                  <div>
                    <strong>PipelineGuard AI</strong>
                    <p>
                      Searching knowledge base and generating answer...
                    </p>
                  </div>
                </div>
              )}
            </div>
          )}

          {error && <div className="error">{error}</div>}
        </section>

        <footer className="input-area">
          <div className="input-settings">
            <label htmlFor="topK">Retrieved chunks:</label>
            <select
              id="topK"
              value={topK}
              onChange={(event) =>
                setTopK(Number(event.target.value))
              }
            >
              <option value={3}>3</option>
              <option value={5}>5</option>
              <option value={10}>10</option>
              <option value={15}>15</option>
            </select>
          </div>

          <div className="input-box">
            <textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Ask PipelineGuard anything..."
              rows={2}
              onKeyDown={(event) => {
                if (
                  event.key === "Enter" &&
                  !event.shiftKey
                ) {
                  event.preventDefault();
                  void sendMessage();
                }
              }}
            />

            <button
              className="send-button"
              onClick={() => void sendMessage()}
              disabled={!question.trim() || loading}
            >
              {loading ? "..." : "↑"}
            </button>
          </div>

          <p className="disclaimer">
            PipelineGuard uses your local knowledge base and AI model.
            Verify important operational decisions before execution.
          </p>
        </footer>
      </main>
    </div>
  );
}

export default App;
