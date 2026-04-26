import { useEffect, useMemo, useState } from "react";

const emptyManualInputs = {
  flow_duration: 210,
  total_fwd_packets: 18,
  total_backward_packets: 12,
  fwd_packet_length_mean: 72.5,
  bwd_packet_length_mean: 54.4,
  packet_rate: 45,
  protocol_type_enc: 0
};

const authInitialState = {
  login: { username: "", password: "" },
  register: { fullName: "", username: "", email: "", password: "" }
};

async function apiRequest(path, options = {}) {
  const config = {
    credentials: "include",
    headers: {},
    ...options
  };

  if (!(options.body instanceof FormData)) {
    config.headers["Content-Type"] = "application/json";
  }

  const response = await fetch(path, config);
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.message || "Request failed.");
  }
  return payload;
}

function StatPill({ label, value, accent = "emerald" }) {
  return (
    <div className={`stat-pill stat-pill--${accent}`}>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function ModelBar({ model }) {
  return (
    <div className="model-bar">
      <div className="model-bar__header">
        <div>
          <h4>{model.name}</h4>
          <p>{model.recommended ? "Recommended for default inference" : "Available for comparison and benchmarking"}</p>
        </div>
        <span className={`tag ${model.recommended ? "tag--success" : "tag--neutral"}`}>
          {model.recommended ? "Recommended" : "Available"}
        </span>
      </div>
      <div className="progress-line">
        <div className="progress-line__fill" style={{ width: `${Math.max(model.accuracy, 6)}%` }} />
      </div>
      <div className="metric-row">
        <span>Accuracy {model.accuracy}%</span>
        <span>Precision {model.precision}%</span>
        <span>Recall {model.recall}%</span>
        <span>F1 {model.f1Score}%</span>
      </div>
    </div>
  );
}

function AuthScreen({
  authMode,
  setAuthMode,
  forms,
  setForms,
  onLogin,
  onRegister,
  statusMessage,
  shellData
}) {
  const featurePreview = shellData?.features?.slice(0, 3) || [];
  const topModels = shellData?.modelRankings?.slice(0, 3) || [];

  function updateForm(section, field, value) {
    setForms((current) => ({
      ...current,
      [section]: {
        ...current[section],
        [field]: value
      }
    }));
  }

  return (
    <div className="auth-shell">
      <section className="hero-panel">
        <div className="hero-panel__copy">
          <span className="eyebrow">M.Tech Cyber Security Project</span>
          <h1>Industrial IoT threat detection with a sharper, presentation-ready interface.</h1>
          <p>
            A single platform for secure client access, model comparison, threat prediction, project analytics,
            and guided support for your demo audience.
          </p>
          <div className="hero-panel__stats">
            <StatPill label="Project Lead" value="Sudarshan Udupa" accent="cyan" />
            <StatPill label="Best Model" value={shellData?.project?.bestModel || "Random Forest"} accent="amber" />
            <StatPill label="Live Modes" value="Manual + CSV" accent="emerald" />
          </div>
        </div>
        <div className="hero-panel__surface">
          <div className="surface-card">
            <h3>Threat intelligence focus</h3>
            <ul className="surface-list">
              {featurePreview.map((feature) => (
                <li key={feature.key}>
                  <strong>{feature.label}</strong>
                  <span>{feature.description}</span>
                </li>
              ))}
            </ul>
          </div>
          <div className="surface-card">
            <h3>Top algorithms</h3>
            <div className="mini-rankings">
              {topModels.map((model) => (
                <div key={model.name} className="mini-rankings__item">
                  <strong>{model.name}</strong>
                  <span>{model.accuracy}% accuracy</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      <section className="auth-panel">
        <div className="auth-panel__tabs">
          <button
            className={authMode === "login" ? "tab-button tab-button--active" : "tab-button"}
            onClick={() => setAuthMode("login")}
          >
            Login
          </button>
          <button
            className={authMode === "register" ? "tab-button tab-button--active" : "tab-button"}
            onClick={() => setAuthMode("register")}
          >
            Register
          </button>
        </div>

        {statusMessage ? <div className="notice">{statusMessage}</div> : null}

        {authMode === "login" ? (
          <form
            className="auth-form"
            onSubmit={(event) => {
              event.preventDefault();
              onLogin();
            }}
          >
            <h2>Welcome back</h2>
            <p>Sign in as admin or client to start predictions and review project insights.</p>
            <label>
              Username or email
              <input
                value={forms.login.username}
                onChange={(event) => updateForm("login", "username", event.target.value)}
                placeholder="sudarshan or your email"
              />
            </label>
            <label>
              Password
              <input
                type="password"
                value={forms.login.password}
                onChange={(event) => updateForm("login", "password", event.target.value)}
                placeholder="Enter your password"
              />
            </label>
            <button className="primary-button" type="submit">
              Access platform
            </button>
            <div className="hint-box">
              <strong>Admin quick access</strong>
              <span>
                Username: <code>sudarshan</code> | Email: <code>udupasudarshan359@gmail.com</code>
              </span>
            </div>
          </form>
        ) : (
          <form
            className="auth-form"
            onSubmit={(event) => {
              event.preventDefault();
              onRegister();
            }}
          >
            <h2>Create client access</h2>
            <p>Anyone you share the link with can register as a client and use the prediction workspace.</p>
            <label>
              Full name
              <input
                value={forms.register.fullName}
                onChange={(event) => updateForm("register", "fullName", event.target.value)}
                placeholder="Enter full name"
              />
            </label>
            <label>
              Username
              <input
                value={forms.register.username}
                onChange={(event) => updateForm("register", "username", event.target.value)}
                placeholder="Choose a username"
              />
            </label>
            <label>
              Email
              <input
                type="email"
                value={forms.register.email}
                onChange={(event) => updateForm("register", "email", event.target.value)}
                placeholder="name@example.com"
              />
            </label>
            <label>
              Password
              <input
                type="password"
                value={forms.register.password}
                onChange={(event) => updateForm("register", "password", event.target.value)}
                placeholder="Create a password"
              />
            </label>
            <button className="primary-button" type="submit">
              Create account
            </button>
          </form>
        )}
      </section>
    </div>
  );
}

function DashboardView({ dashboardData, shellData, user, onOpenPrediction }) {
  const recentPredictions = dashboardData?.recentPredictions || [];
  const project = dashboardData?.project || shellData?.project || {};
  const modelRankings = dashboardData?.modelRankings || shellData?.modelRankings || [];
  const features = dashboardData?.features || shellData?.features || [];

  return (
    <div className="view-stack">
      <section className="banner">
        <div>
          <span className="eyebrow">Client workspace</span>
          <h2>Welcome, {user.fullName}.</h2>
          <p>
            Run cyber threat predictions, compare algorithm accuracy, and present your Industrial IoT results in a
            cleaner, more credible way.
          </p>
        </div>
        <div className="banner__actions">
          <button className="primary-button" onClick={onOpenPrediction}>
            Open prediction lab
          </button>
          <a className="secondary-button" href={`mailto:${project.ownerEmail || "udupasudarshan359@gmail.com"}`}>
            Contact project lead
          </a>
        </div>
      </section>

      <section className="grid-four">
        <div className="info-tile">
          <span>Total Predictions</span>
          <strong>{dashboardData?.stats?.totalPredictions ?? 0}</strong>
        </div>
        <div className="info-tile">
          <span>Available Models</span>
          <strong>{dashboardData?.stats?.availableModels ?? modelRankings.length}</strong>
        </div>
        <div className="info-tile">
          <span>Recommended Model</span>
          <strong>{dashboardData?.stats?.recommendedModel || shellData?.project?.bestModel}</strong>
        </div>
        <div className="info-tile">
          <span>Project Lead</span>
          <strong>{project.owner || "Sudarshan Udupa"}</strong>
        </div>
      </section>

      <section className="layout-two">
        <div className="panel">
          <div className="panel__header">
            <h3>Model leaderboard</h3>
            <p>Accuracy and weighted performance metrics generated from the trained IIoT dataset.</p>
          </div>
          <div className="stack-list">
            {modelRankings.map((model) => (
              <ModelBar key={model.name} model={model} />
            ))}
          </div>
        </div>

        <div className="panel">
          <div className="panel__header">
            <h3>Recent activity</h3>
            <p>Your latest prediction runs and their saved outputs.</p>
          </div>
          {recentPredictions.length ? (
            <div className="table-like">
              {recentPredictions.map((item) => (
                <div key={item.id} className="table-like__row">
                  <div>
                    <strong>{item.modelUsed}</strong>
                    <span>{item.inputType === "csv" ? item.filename : "Manual scenario"}</span>
                  </div>
                  <div>
                    <span className="tag tag--neutral">{item.timestamp}</span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">
              <strong>No predictions yet</strong>
              <span>Use the prediction lab to generate your first result.</span>
            </div>
          )}
        </div>
      </section>

      <section className="layout-two">
        <div className="panel">
          <div className="panel__header">
            <h3>Input requirements</h3>
            <p>Every manual prediction and CSV upload should match these Industrial IoT traffic features.</p>
          </div>
          <div className="requirements-grid">
            {features.map((feature) => (
              <div key={feature.key} className="requirement-chip">
                <strong>{feature.label}</strong>
                <span>{feature.description}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="panel panel--accent">
          <div className="panel__header">
            <h3>Project contact</h3>
            <p>Clients can use this section for feedback, clarification, or follow-up queries.</p>
          </div>
          <div className="contact-block">
            <strong>{project.owner || "Sudarshan Udupa"}</strong>
            <span>{project.ownerEmail || "udupasudarshan359@gmail.com"}</span>
            <span>M.Tech Project Lead</span>
          </div>
        </div>
      </section>
    </div>
  );
}

function PredictionView({
  shellData,
  manualInputs,
  setManualInputs,
  selectedModel,
  setSelectedModel,
  compareAll,
  setCompareAll,
  onManualPredict,
  onUploadPredict,
  uploadFile,
  setUploadFile,
  predictionResult,
  statusMessage
}) {
  const models = shellData?.modelRankings || [];
  const protocolOptions = shellData?.protocolOptions || [];
  const result = predictionResult?.result;
  const comparison = predictionResult?.comparison;
  const sampleRows = predictionResult?.sampleRows || [];

  function setField(name, value) {
    setManualInputs((current) => ({
      ...current,
      [name]: name === "protocol_type_enc" ? Number(value) : value
    }));
  }

  return (
    <div className="view-stack">
      <section className="banner">
        <div>
          <span className="eyebrow">Prediction lab</span>
          <h2>Run manual or CSV-based threat detection.</h2>
          <p>Select a model, submit network traffic features, and review the predicted outcome with accuracy context.</p>
        </div>
        <div className="banner__actions">
          <button className="secondary-button" onClick={() => window.location.assign("/api/sample-template")}>
            Download sample CSV
          </button>
        </div>
      </section>

      {statusMessage ? <div className="notice">{statusMessage}</div> : null}

      <section className="layout-two">
        <div className="panel">
          <div className="panel__header">
            <h3>Manual scenario input</h3>
            <p>Use this for focused demos, algorithm comparison, and quick result walkthroughs.</p>
          </div>
          <div className="field-grid">
            {shellData.features.map((feature) => (
              <label key={feature.key}>
                {feature.label}
                {feature.key === "protocol_type_enc" ? (
                  <select
                    value={manualInputs[feature.key]}
                    onChange={(event) => setField(feature.key, event.target.value)}
                  >
                    {protocolOptions.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    type="number"
                    step="any"
                    value={manualInputs[feature.key]}
                    onChange={(event) => setField(feature.key, Number(event.target.value))}
                  />
                )}
              </label>
            ))}
          </div>
          <div className="control-row">
            <label>
              Select model
              <select value={selectedModel} onChange={(event) => setSelectedModel(event.target.value)}>
                <option value="Auto Select">Auto Select (Recommended)</option>
                {models.map((model) => (
                  <option key={model.name} value={model.name}>
                    {model.name} ({model.accuracy}%)
                  </option>
                ))}
              </select>
            </label>
            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={compareAll}
                onChange={(event) => setCompareAll(event.target.checked)}
              />
              Compare all models for this single input
            </label>
          </div>
          <button className="primary-button" onClick={onManualPredict}>
            Run manual prediction
          </button>
        </div>

        <div className="panel">
          <div className="panel__header">
            <h3>CSV batch analysis</h3>
            <p>Upload network traffic rows with the required seven fields for broader result summaries.</p>
          </div>
          <label>
            Select model
            <select value={selectedModel} onChange={(event) => setSelectedModel(event.target.value)}>
              <option value="Auto Select">Auto Select (Recommended)</option>
              {models.map((model) => (
                <option key={model.name} value={model.name}>
                  {model.name} ({model.accuracy}%)
                </option>
              ))}
            </select>
          </label>
          <label className="upload-zone">
            <input
              type="file"
              accept=".csv"
              onChange={(event) => setUploadFile(event.target.files?.[0] || null)}
            />
            <div>
              <strong>{uploadFile ? uploadFile.name : "Choose a CSV file"}</strong>
              <span>The app validates required columns before inference.</span>
            </div>
          </label>
          <button className="primary-button" onClick={onUploadPredict}>
            Run CSV analysis
          </button>
        </div>
      </section>

      <section className="panel">
        <div className="panel__header">
          <h3>Prediction results</h3>
          <p>Review threat label, algorithm accuracy, confidence score, and saved comparison insight.</p>
        </div>
        {result ? (
          <div className="result-layout">
            <div className="result-hero">
              <div className="result-hero__headline">
                <span className="eyebrow">Primary outcome</span>
                <h3>{result.predictions?.[0] || "Batch analysis completed"}</h3>
              </div>
              <div className="result-hero__meta">
                <StatPill label="Model Used" value={result.modelName} accent="cyan" />
                <StatPill label="Accuracy" value={`${result.accuracy}%`} accent="emerald" />
                <StatPill
                  label="Confidence"
                  value={result.confidences?.[0] ? `${result.confidences[0]}%` : "Not available"}
                  accent="amber"
                />
              </div>
              <div className="summary-grid">
                {Object.entries(result.summary || {}).map(([label, count]) => (
                  <div key={label} className="summary-chip">
                    <strong>{label}</strong>
                    <span>{count} records</span>
                  </div>
                ))}
              </div>
            </div>

            {comparison?.length ? (
              <div className="panel panel--nested">
                <div className="panel__header">
                  <h3>Algorithm comparison for this input</h3>
                  <p>Helpful for presentation when you want to justify which model performs best.</p>
                </div>
                <div className="table-like">
                  {comparison.map((item) => (
                    <div className="table-like__row" key={item.modelName}>
                      <div>
                        <strong>{item.modelName}</strong>
                        <span>{item.prediction}</span>
                      </div>
                      <div className="row-metrics">
                        <span>{item.accuracy}% accuracy</span>
                        <span>{item.confidence ? `${item.confidence}% confidence` : "Confidence N/A"}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : null}

            {sampleRows.length ? (
              <div className="panel panel--nested">
                <div className="panel__header">
                  <h3>CSV sample output</h3>
                  <p>Preview of the first analyzed records from the uploaded file.</p>
                </div>
                <div className="table-like">
                  {sampleRows.map((row) => (
                    <div className="table-like__row" key={row.row}>
                      <div>
                        <strong>Row {row.row}</strong>
                        <span>{row.prediction}</span>
                      </div>
                      <div className="row-metrics">
                        <span>{row.confidence ? `${row.confidence}% confidence` : "Confidence N/A"}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : null}
          </div>
        ) : (
          <div className="empty-state">
            <strong>No prediction yet</strong>
            <span>Submit a manual scenario or a CSV file to see the output here.</span>
          </div>
        )}
      </section>
    </div>
  );
}

function AdminView({ adminData }) {
  const stats = adminData?.stats || {};
  const users = adminData?.users || [];
  const recentPredictions = adminData?.recentPredictions || [];
  const feedback = adminData?.feedback || [];

  return (
    <div className="view-stack">
      <section className="banner">
        <div>
          <span className="eyebrow">Admin console</span>
          <h2>Project-wide visibility for users, predictions, and feedback.</h2>
          <p>Use this area to supervise shared client access and review how the platform is being used.</p>
        </div>
      </section>

      <section className="grid-four">
        <div className="info-tile">
          <span>Total Users</span>
          <strong>{stats.totalUsers ?? 0}</strong>
        </div>
        <div className="info-tile">
          <span>Client Accounts</span>
          <strong>{stats.totalClients ?? 0}</strong>
        </div>
        <div className="info-tile">
          <span>Predictions Logged</span>
          <strong>{stats.totalPredictions ?? 0}</strong>
        </div>
        <div className="info-tile">
          <span>Feedback Entries</span>
          <strong>{stats.totalFeedback ?? 0}</strong>
        </div>
      </section>

      <section className="layout-two">
        <div className="panel">
          <div className="panel__header">
            <h3>Registered users</h3>
            <p>Admin and client access records stored in the local project database.</p>
          </div>
          <div className="table-like">
            {users.map((user) => (
              <div key={user.id} className="table-like__row">
                <div>
                  <strong>{user.fullName}</strong>
                  <span>{user.email}</span>
                </div>
                <div className="row-metrics">
                  <span>{user.username}</span>
                  <span className={`tag ${user.role === "admin" ? "tag--success" : "tag--neutral"}`}>
                    {user.role}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="panel">
          <div className="panel__header">
            <h3>Recent prediction logs</h3>
            <p>Latest analysis activity across client and admin users.</p>
          </div>
          <div className="table-like">
            {recentPredictions.map((item) => (
              <div key={item.id} className="table-like__row">
                <div>
                  <strong>{item.modelUsed}</strong>
                  <span>{item.username || "Unknown user"}</span>
                </div>
                <div className="row-metrics">
                  <span>{item.inputType}</span>
                  <span>{item.timestamp}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="panel">
        <div className="panel__header">
          <h3>Feedback inbox</h3>
          <p>Messages submitted from the public contact surface inside the platform.</p>
        </div>
        {feedback.length ? (
          <div className="table-like">
            {feedback.map((entry) => (
              <div className="table-like__row" key={entry.id}>
                <div>
                  <strong>{entry.name}</strong>
                  <span>{entry.email || "No email provided"}</span>
                </div>
                <div className="feedback-message">{entry.message}</div>
              </div>
            ))}
          </div>
        ) : (
          <div className="empty-state">
            <strong>No feedback yet</strong>
            <span>New client messages will appear here.</span>
          </div>
        )}
      </section>
    </div>
  );
}

function ContactView({ contactInfo, feedbackForm, setFeedbackForm, onSubmitFeedback, statusMessage }) {
  return (
    <div className="view-stack">
      <section className="banner">
        <div>
          <span className="eyebrow">Contact and support</span>
          <h2>Direct contact for project feedback and queries.</h2>
          <p>Keep this visible for faculty, evaluators, or clients who want quick clarification or collaboration.</p>
        </div>
      </section>

      {statusMessage ? <div className="notice">{statusMessage}</div> : null}

      <section className="layout-two">
        <div className="panel panel--accent">
          <div className="panel__header">
            <h3>Project lead</h3>
            <p>Primary contact for demo questions, feedback, and project discussion.</p>
          </div>
          <div className="contact-card">
            <strong>{contactInfo?.name || "Sudarshan Udupa"}</strong>
            <span>{contactInfo?.title || "M.Tech Project Lead"}</span>
            <a href={`mailto:${contactInfo?.email || "udupasudarshan359@gmail.com"}`}>
              {contactInfo?.email || "udupasudarshan359@gmail.com"}
            </a>
          </div>
        </div>

        <form
          className="panel"
          onSubmit={(event) => {
            event.preventDefault();
            onSubmitFeedback();
          }}
        >
          <div className="panel__header">
            <h3>Send feedback</h3>
            <p>Capture client questions and comments directly inside the project interface.</p>
          </div>
          <label>
            Name
            <input
              value={feedbackForm.name}
              onChange={(event) => setFeedbackForm((current) => ({ ...current, name: event.target.value }))}
              placeholder="Your name"
            />
          </label>
          <label>
            Email
            <input
              type="email"
              value={feedbackForm.email}
              onChange={(event) => setFeedbackForm((current) => ({ ...current, email: event.target.value }))}
              placeholder="name@example.com"
            />
          </label>
          <label>
            Message
            <textarea
              rows="6"
              value={feedbackForm.message}
              onChange={(event) => setFeedbackForm((current) => ({ ...current, message: event.target.value }))}
              placeholder="Share your feedback or query here"
            />
          </label>
          <button className="primary-button" type="submit">
            Send message
          </button>
        </form>
      </section>
    </div>
  );
}

function ChatWidget() {
  const [open, setOpen] = useState(false);
  const [message, setMessage] = useState("");
  const [conversation, setConversation] = useState([
    {
      role: "assistant",
      text: "Hello. I can answer questions about models, inputs, threat labels, or how to use this project."
    }
  ]);

  async function sendMessage() {
    if (!message.trim()) {
      return;
    }

    const outgoing = message.trim();
    setConversation((current) => [...current, { role: "user", text: outgoing }]);
    setMessage("");

    try {
      const payload = await apiRequest("/api/chat", {
        method: "POST",
        body: JSON.stringify({ message: outgoing })
      });
      setConversation((current) => [...current, { role: "assistant", text: payload.reply }]);
    } catch (error) {
      setConversation((current) => [
        ...current,
        { role: "assistant", text: "I hit a small problem while responding. Please try again." }
      ]);
    }
  }

  return (
    <div className="chat-widget">
      {open ? (
        <div className="chat-widget__panel">
          <div className="chat-widget__header">
            <div>
              <strong>Project Assistant</strong>
              <span>Instant help for clients and evaluators</span>
            </div>
            <button className="icon-button" onClick={() => setOpen(false)}>
              Close
            </button>
          </div>
          <div className="chat-widget__messages">
            {conversation.map((entry, index) => (
              <div
                key={`${entry.role}-${index}`}
                className={entry.role === "user" ? "bubble bubble--user" : "bubble bubble--assistant"}
              >
                {entry.text}
              </div>
            ))}
          </div>
          <div className="chat-widget__composer">
            <input
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") {
                  sendMessage();
                }
              }}
              placeholder="Ask about accuracy, input fields, or contact details"
            />
            <button className="primary-button" onClick={sendMessage}>
              Send
            </button>
          </div>
        </div>
      ) : (
        <button className="chat-widget__launcher" onClick={() => setOpen(true)}>
          Need help?
        </button>
      )}
    </div>
  );
}

export default function App() {
  const [shellData, setShellData] = useState({
    features: [],
    protocolOptions: [],
    modelRankings: [],
    project: {}
  });
  const [user, setUser] = useState(null);
  const [dashboardData, setDashboardData] = useState(null);
  const [adminData, setAdminData] = useState(null);
  const [contactInfo, setContactInfo] = useState(null);
  const [activeView, setActiveView] = useState("dashboard");
  const [authMode, setAuthMode] = useState("login");
  const [forms, setForms] = useState(authInitialState);
  const [manualInputs, setManualInputs] = useState(emptyManualInputs);
  const [selectedModel, setSelectedModel] = useState("Auto Select");
  const [compareAll, setCompareAll] = useState(true);
  const [uploadFile, setUploadFile] = useState(null);
  const [predictionResult, setPredictionResult] = useState(null);
  const [feedbackForm, setFeedbackForm] = useState({ name: "", email: "", message: "" });
  const [statusMessage, setStatusMessage] = useState("Loading project workspace...");
  const [loading, setLoading] = useState(true);

  const navigation = useMemo(() => {
    const base = [
      { key: "dashboard", label: "Dashboard" },
      { key: "prediction", label: "Prediction Lab" },
      { key: "contact", label: "Contact" }
    ];
    if (user?.role === "admin") {
      base.splice(2, 0, { key: "admin", label: "Admin Console" });
    }
    return base;
  }, [user]);

  async function bootstrap() {
    try {
      setLoading(true);
      const sessionPayload = await apiRequest("/api/session");
      setShellData(sessionPayload.data);
      if (sessionPayload.authenticated) {
        setUser(sessionPayload.user);
        await Promise.all([loadClientDashboard(), loadContactInfo()]);
        if (sessionPayload.user.role === "admin") {
          await loadAdminDashboard();
        }
        setStatusMessage("Project workspace ready.");
      } else {
        await loadContactInfo();
        setStatusMessage("Login or register to continue.");
      }
    } catch (error) {
      setStatusMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function loadClientDashboard() {
    const payload = await apiRequest("/api/dashboard/client");
    setDashboardData(payload);
  }

  async function loadAdminDashboard() {
    const payload = await apiRequest("/api/dashboard/admin");
    setAdminData(payload);
  }

  async function loadContactInfo() {
    const payload = await apiRequest("/api/contact");
    setContactInfo(payload.contact);
  }

  useEffect(() => {
    bootstrap();
  }, []);

  async function handleLogin() {
    try {
      setStatusMessage("Signing you in...");
      const payload = await apiRequest("/api/login", {
        method: "POST",
        body: JSON.stringify(forms.login)
      });
      setUser(payload.user);
      await Promise.all([loadClientDashboard(), loadContactInfo()]);
      if (payload.user.role === "admin") {
        await loadAdminDashboard();
      }
      setActiveView("dashboard");
      setStatusMessage("Login successful.");
    } catch (error) {
      setStatusMessage(error.message);
    }
  }

  async function handleRegister() {
    try {
      setStatusMessage("Creating account...");
      const payload = await apiRequest("/api/register", {
        method: "POST",
        body: JSON.stringify(forms.register)
      });
      setUser(payload.user);
      await Promise.all([loadClientDashboard(), loadContactInfo()]);
      if (payload.user.role === "admin") {
        await loadAdminDashboard();
      }
      setActiveView("dashboard");
      setStatusMessage("Registration successful.");
    } catch (error) {
      setStatusMessage(error.message);
    }
  }

  async function handleLogout() {
    try {
      await apiRequest("/api/logout", { method: "POST", body: JSON.stringify({}) });
      setUser(null);
      setDashboardData(null);
      setAdminData(null);
      setPredictionResult(null);
      setStatusMessage("Logged out successfully.");
    } catch (error) {
      setStatusMessage(error.message);
    }
  }

  async function handleManualPredict() {
    try {
      setStatusMessage("Running manual prediction...");
      const payload = await apiRequest("/api/predict/manual", {
        method: "POST",
        body: JSON.stringify({
          model: selectedModel,
          compareAll,
          inputs: manualInputs
        })
      });
      setPredictionResult(payload);
      setActiveView("prediction");
      setStatusMessage("Manual prediction completed.");
      await loadClientDashboard();
      if (user?.role === "admin") {
        await loadAdminDashboard();
      }
    } catch (error) {
      setStatusMessage(error.message);
    }
  }

  async function handleUploadPredict() {
    if (!uploadFile) {
      setStatusMessage("Please choose a CSV file first.");
      return;
    }

    try {
      setStatusMessage("Analyzing uploaded CSV...");
      const formData = new FormData();
      formData.append("model", selectedModel);
      formData.append("file", uploadFile);
      const payload = await apiRequest("/api/predict/upload", {
        method: "POST",
        body: formData
      });
      setPredictionResult(payload);
      setActiveView("prediction");
      setStatusMessage("CSV analysis completed.");
      await loadClientDashboard();
      if (user?.role === "admin") {
        await loadAdminDashboard();
      }
    } catch (error) {
      setStatusMessage(error.message);
    }
  }

  async function handleFeedbackSubmit() {
    try {
      setStatusMessage("Sending feedback...");
      await apiRequest("/api/contact", {
        method: "POST",
        body: JSON.stringify(feedbackForm)
      });
      setFeedbackForm({ name: "", email: "", message: "" });
      setStatusMessage("Feedback sent successfully.");
      if (user?.role === "admin") {
        await loadAdminDashboard();
      }
    } catch (error) {
      setStatusMessage(error.message);
    }
  }

  if (loading) {
    return (
      <div className="loading-screen">
        <div className="loading-screen__panel">
          <strong>Preparing the project workspace</strong>
          <span>{statusMessage}</span>
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="app-shell">
        <AuthScreen
          authMode={authMode}
          setAuthMode={setAuthMode}
          forms={forms}
          setForms={setForms}
          onLogin={handleLogin}
          onRegister={handleRegister}
          statusMessage={statusMessage}
          shellData={shellData}
        />
        <ChatWidget />
      </div>
    );
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand-block">
          <span className="brand-block__eyebrow">Industrial IoT Cyber Threat Intelligence</span>
          <strong>{shellData.project.title}</strong>
        </div>
        <nav className="nav-tabs">
          {navigation.map((item) => (
            <button
              key={item.key}
              className={activeView === item.key ? "tab-button tab-button--active" : "tab-button"}
              onClick={() => setActiveView(item.key)}
            >
              {item.label}
            </button>
          ))}
        </nav>
        <div className="topbar__actions">
          <div className="identity-chip">
            <strong>{user.fullName}</strong>
            <span>{user.role}</span>
          </div>
          <button className="secondary-button" onClick={handleLogout}>
            Logout
          </button>
        </div>
      </header>

      <main className="main-shell">
        {activeView === "dashboard" ? (
          <DashboardView
            dashboardData={dashboardData}
            shellData={shellData}
            user={user}
            onOpenPrediction={() => setActiveView("prediction")}
          />
        ) : null}

        {activeView === "prediction" ? (
          <PredictionView
            shellData={shellData}
            manualInputs={manualInputs}
            setManualInputs={setManualInputs}
            selectedModel={selectedModel}
            setSelectedModel={setSelectedModel}
            compareAll={compareAll}
            setCompareAll={setCompareAll}
            onManualPredict={handleManualPredict}
            onUploadPredict={handleUploadPredict}
            uploadFile={uploadFile}
            setUploadFile={setUploadFile}
            predictionResult={predictionResult}
            statusMessage={statusMessage}
          />
        ) : null}

        {activeView === "admin" && user.role === "admin" ? <AdminView adminData={adminData} /> : null}

        {activeView === "contact" ? (
          <ContactView
            contactInfo={contactInfo}
            feedbackForm={feedbackForm}
            setFeedbackForm={setFeedbackForm}
            onSubmitFeedback={handleFeedbackSubmit}
            statusMessage={statusMessage}
          />
        ) : null}
      </main>

      <ChatWidget />
    </div>
  );
}
