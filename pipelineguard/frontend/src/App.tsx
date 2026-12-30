
import { useEffect, useState } from "react";
import "./App.css";

type WorkspaceView = "assistant" | "knowledge" | "monitoring" | "incidents";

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
  status: string;
  tools_used: string[];
  tool_failures: string[];
}

interface Message {
  role: "user" | "assistant";
  content: string;
  response?: ChatResponse;
}

interface KnowledgeDocument {
  document_id: string;
  source: string;
  document_type: string;
  chunk_count: number;
  expected_chunks: number;
}

interface KnowledgeBaseData {
  data_source: string;
  documents: KnowledgeDocument[];
  total_documents: number;
  total_chunks: number;
}

interface JobSummary {
  workspace_id?: string;
  job_id?: string;
  job_name?: string;
  total_runs: number;
  failed_runs: number;
  successful_runs: number;
  avg_duration_seconds: number | null;
}

interface BillingUsageSummary {
  workspace_id?: string;
  job_id?: string;
  total_usage_quantity: number;
}

interface MonitoringData {
  data_source: string;
  summary: {
    jobs: number;
    total_runs: number;
    failed_runs: number;
    successful_runs: number;
  };
  jobs: JobSummary[];
  billing_usage: BillingUsageSummary[];
}

interface IncidentData {
  data_source: string;
  total_incidents: number;
  alerts_by_severity: Array<{ severity: string; count: number }>;
  details_available: boolean;
}

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

function App() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [jobId, setJobId] = useState("");
  const [loading, setLoading] = useState(false);
  const [topK, setTopK] = useState(5);
  const [error, setError] = useState("");
  const [activeView, setActiveView] = useState<WorkspaceView>("assistant");
  const [knowledgeData, setKnowledgeData] = useState<KnowledgeBaseData | null>(
    null
  );
  const [monitoringData, setMonitoringData] =
    useState<MonitoringData | null>(null);
  const [incidentData, setIncidentData] = useState<IncidentData | null>(null);
  const [pageLoading, setPageLoading] = useState(false);
  const [pageError, setPageError] = useState("");

  useEffect(() => {
    if (activeView === "assistant") return;

    const controller = new AbortController();
    const endpoint = {
      knowledge: "/api/v1/knowledge-base",
      monitoring: "/api/v1/monitoring",
      incidents: "/api/v1/incidents",
    }[activeView];

    async function loadView() {
      setPageLoading(true);
      setPageError("");
      try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
          signal: controller.signal,
        });
        if (!response.ok) {
          const errorData = await response.json();
          throw new Error(
            errorData.detail || `Unable to load ${activeView}.`
          );
        }

        if (activeView === "knowledge") {
          setKnowledgeData((await response.json()) as KnowledgeBaseData);
        } else if (activeView === "monitoring") {
          setMonitoringData((await response.json()) as MonitoringData);
        } else {
          setIncidentData((await response.json()) as IncidentData);
        }
      } catch (requestError) {
        if (
          requestError instanceof DOMException &&
          requestError.name === "AbortError"
        ) {
          return;
        }
        setPageError(
          requestError instanceof Error
            ? requestError.message
            : `Unable to load ${activeView}.`
        );
      } finally {
        if (!controller.signal.aborted) setPageLoading(false);
      }
    }

    void loadView();
    return () => controller.abort();
  }, [activeView]);

  async function sendMessage(prompt: string = question) {
    const userQuestion = prompt.trim();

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
        `${API_BASE_URL}/api/v1/chat`,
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
    setActiveView("assistant");
  }

  function askAssistant(prompt: string) {
    setActiveView("assistant");
    setQuestion(prompt);
  }

  const viewTitles: Record<WorkspaceView, string> = {
    assistant: "AI Assistant",
    knowledge: "Knowledge Base",
    monitoring: "Pipeline Monitoring",
    incidents: "Incident Analysis",
  };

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
          {(
            [
              ["assistant", "AI Assistant"],
              ["knowledge", "Knowledge Base"],
              ["monitoring", "Pipeline Monitoring"],
              ["incidents", "Incident Analysis"],
            ] as const
          ).map(([view, title]) => (
            <button
              key={view}
              type="button"
              className={`sidebar-item${activeView === view ? " active" : ""}`}
              aria-current={activeView === view ? "page" : undefined}
              onClick={() => setActiveView(view)}
            >
              {title}
            </button>
          ))}
        </div>

        <div className="sidebar-footer">
          <span className="status-dot"></span>
          Local demo data
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <h3>{viewTitles[activeView]}</h3>
            <span>
              {activeView === "assistant"
                ? "Ask questions about your data engineering platform"
                : "Local knowledge and Gold Delta snapshot"}
            </span>
          </div>
          <span className="online-status">
            <span className="status-dot"></span>
            Local mode
          </span>
        </header>

        <section className="chat-area">
          {activeView === "assistant" && (
            <div className="job-investigation">
              <div>
                <span className="job-investigation-label">
                  LIVE DATABRICKS LOOKUP
                </span>
                <h2>Investigate a job run</h2>
                <p>
                  Enter a job ID to review recent runs, failed tasks, and
                  available recovery clues.
                </p>
              </div>
              <form
                className="job-investigation-form"
                onSubmit={(event) => {
                  event.preventDefault();
                  const normalizedJobId = jobId.trim();
                  if (!/^[1-9]\d*$/.test(normalizedJobId)) {
                    setError("Enter a valid positive Databricks job ID.");
                    return;
                  }
                  void sendMessage(
                    `Investigate Databricks job ID ${normalizedJobId} using the latest live job and task run evidence. Summarize failed runs and failed tasks, compare with the previous successful run if available, and distinguish observed errors from likely causes.`
                  );
                }}
              >
                <label htmlFor="jobId">Databricks job ID</label>
                <div className="job-id-entry">
                  <input
                    id="jobId"
                    type="text"
                    inputMode="numeric"
                    pattern="[0-9]+"
                    maxLength={19}
                    placeholder="e.g. 123480618423126"
                    value={jobId}
                    onChange={(event) => setJobId(event.target.value)}
                    required
                  />
                  <button
                    type="submit"
                    className="primary-action"
                    disabled={!jobId.trim() || loading}
                  >
                    {loading ? "Investigating..." : "Investigate"}
                  </button>
                </div>
              </form>
            </div>
          )}
          {activeView === "assistant" && (messages.length === 0 ? (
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
                          {message.response.tools_used?.length > 0 && (
                            <span>
                              Tools: {message.response.tools_used.join(", ")}
                            </span>
                          )}
                          {(message.response.tools_used.includes("get_job_runs") ||
                            message.response.tools_used.includes("get_incidents")) && (
                            <span className="live-data-indicator">
                              Live Databricks evidence
                            </span>
                          )}
                        </div>

                        {message.response.tool_failures?.length > 0 && (
                          <p className="tool-warning">
                            Operational data was not verified for:{" "}
                            {message.response.tool_failures.join(", ")}.
                          </p>
                        )}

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
          ))}
          {activeView === "knowledge" && (
            <div className="workspace-page">
              <div className="page-intro">
                <h1>Indexed knowledge</h1>
                <p>
                  Runbooks and documentation available to the local assistant.
                </p>
                <button
                  type="button"
                  className="primary-action"
                  onClick={() =>
                    askAssistant(
                      "Search the knowledge base for Delta Lake troubleshooting guidance."
                    )
                  }
                >
                  Search with AI Assistant
                </button>
              </div>
              {pageLoading && (
                <p className="page-state">Loading indexed sources…</p>
              )}
              {pageError && (
                <p className="page-state page-error">{pageError}</p>
              )}
              {knowledgeData && (
                <>
                  <p className="data-source">{knowledgeData.data_source}</p>
                  <div className="metric-grid">
                    <MetricCard
                      label="Documents"
                      value={knowledgeData.total_documents}
                    />
                    <MetricCard
                      label="Indexed chunks"
                      value={knowledgeData.total_chunks}
                    />
                  </div>
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Source</th>
                          <th>Type</th>
                          <th>Chunks</th>
                        </tr>
                      </thead>
                      <tbody>
                        {knowledgeData.documents.map((document) => (
                          <tr key={document.document_id}>
                            <td>{document.source}</td>
                            <td>{document.document_type}</td>
                            <td>
                              {document.chunk_count} / {document.expected_chunks}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                    {knowledgeData.documents.length === 0 && (
                      <p className="page-state">
                        No documents are indexed yet.
                      </p>
                    )}
                  </div>
                </>
              )}
            </div>
          )}
          {activeView === "monitoring" && (
            <div className="workspace-page">
              <div className="page-intro">
                <h1>Pipeline overview</h1>
                <p>
                  Read-only summary from the local Gold Delta snapshot. Live
                  Databricks telemetry is not connected in this session.
                </p>
              </div>
              {pageLoading && (
                <p className="page-state">Loading local monitoring data…</p>
              )}
              {pageError && (
                <p className="page-state page-error">{pageError}</p>
              )}
              {monitoringData && (
                <>
                  <p className="data-source">{monitoringData.data_source}</p>
                  <div className="metric-grid">
                    <MetricCard label="Jobs" value={monitoringData.summary.jobs} />
                    <MetricCard
                      label="Runs"
                      value={monitoringData.summary.total_runs}
                    />
                    <MetricCard
                      label="Failed runs"
                      value={monitoringData.summary.failed_runs}
                    />
                    <MetricCard
                      label="Successful runs"
                      value={monitoringData.summary.successful_runs}
                    />
                  </div>
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Job</th>
                          <th>Total runs</th>
                          <th>Failed</th>
                          <th>Successful</th>
                          <th>Avg duration (s)</th>
                        </tr>
                      </thead>
                      <tbody>
                        {monitoringData.jobs.map((job) => (
                          <tr key={`${job.workspace_id}-${job.job_id}`}>
                            <td>
                              {job.job_name || "Unnamed job"}
                              <small>
                                {job.job_id} · {job.workspace_id}
                              </small>
                            </td>
                            <td>{job.total_runs}</td>
                            <td>{job.failed_runs}</td>
                            <td>{job.successful_runs}</td>
                            <td>{job.avg_duration_seconds?.toFixed(1) ?? "N/A"}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <p className="data-note">
                    Billing usage records: {monitoringData.billing_usage.length}.
                    Values are usage quantities, not invoice costs.
                  </p>
                </>
              )}
            </div>
          )}
          {activeView === "incidents" && (
            <div className="workspace-page">
              <div className="page-intro">
                <h1>Incident summary</h1>
                <p>
                  Aggregated incident and alert data from local Gold Delta.
                  Detailed live incident records require Databricks integration.
                </p>
              </div>
              {pageLoading && (
                <p className="page-state">Loading incident summary…</p>
              )}
              {pageError && (
                <p className="page-state page-error">{pageError}</p>
              )}
              {incidentData && (
                <>
                  <p className="data-source">{incidentData.data_source}</p>
                  <div className="metric-grid">
                    <MetricCard
                      label="Incidents in history"
                      value={incidentData.total_incidents}
                    />
                    <MetricCard
                      label="Alert categories"
                      value={incidentData.alerts_by_severity.length}
                    />
                  </div>
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Alert severity</th>
                          <th>Count</th>
                        </tr>
                      </thead>
                      <tbody>
                        {incidentData.alerts_by_severity.map((alert) => (
                          <tr key={alert.severity}>
                            <td>{alert.severity}</td>
                            <td>{alert.count}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  {!incidentData.details_available && (
                    <p className="data-note">
                      This local snapshot contains aggregate counts only, not
                      individual incident details.
                    </p>
                  )}
                  <button
                    type="button"
                    className="secondary-action"
                    onClick={() =>
                      askAssistant(
                        "How should I investigate and document a pipeline incident?"
                      )
                    }
                  >
                    Ask about incident investigation
                  </button>
                </>
              )}
            </div>
          )}

          {activeView === "assistant" && error && (
            <div className="error">{error}</div>
          )}
        </section>

        {activeView === "assistant" && <footer className="input-area">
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
              placeholder="Ask a question, or enter a job ID above for a live investigation..."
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
            Live job investigations require Databricks API access configured
            on the PipelineGuard server. Verify important decisions before
            taking action.
          </p>
        </footer>}
      </main>
    </div>
  );
}

function MetricCard({ label, value }: { label: string; value: number }) {
  return (
    <div className="metric-card">
      <span>{label}</span>
      <strong>{value.toLocaleString()}</strong>
    </div>
  );
}

export default App;
