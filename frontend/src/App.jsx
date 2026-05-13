import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import { PublicClientApplication } from "@azure/msal-browser";
import "./styles/main.css";

const API_BASE = "http://127.0.0.1:8000";

function App() {
  const [question, setQuestion] = useState("What are the biggest operational issues this hour?");
  const [timeframe, setTimeframe] = useState("hourly");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const [authConfig, setAuthConfig] = useState(null);
  const [msalClient, setMsalClient] = useState(null);
  const [account, setAccount] = useState(null);

  // INIT AUTH
  useEffect(() => {
    fetch(`${API_BASE}/auth/config`)
      .then((res) => res.json())
      .then(async (config) => {
        setAuthConfig(config);

        if (config.entra_auth_enabled && config.client_id && config.tenant_id) {
          const client = new PublicClientApplication({
            auth: {
              clientId: config.client_id,
              authority: `https://login.microsoftonline.com/${config.tenant_id}`,
              redirectUri: window.location.origin,
            },
            cache: {
              cacheLocation: "sessionStorage",
            },
          });

          await client.initialize();

          const response = await client.handleRedirectPromise();

          if (response) {
            client.setActiveAccount(response.account);
            setAccount(response.account);
          } else {
            const existing = client.getAllAccounts()[0];
            if (existing) {
              client.setActiveAccount(existing);
              setAccount(existing);
            }
          }

          setMsalClient(client);
        }
      });
  }, []);

  // TOKEN
  async function getAccessToken() {
    if (!authConfig?.entra_auth_enabled) return null;
    if (!msalClient || !account) return null;

    try {
      const response = await msalClient.acquireTokenSilent({
        scopes: [`api://${authConfig.client_id}/access_as_user`],
        account,
      });
      return response.accessToken;
    } catch {
      await msalClient.acquireTokenRedirect({
        scopes: [`api://${authConfig.client_id}/access_as_user`],
      });
      return null;
    }
  }

  // LOGIN
  async function signIn() {
    if (!msalClient) return;

    await msalClient.loginRedirect({
      scopes: [`api://${authConfig.client_id}/access_as_user`],
    });
  }

  // RUN DEMO
  async function runDemo() {
    setLoading(true);

    try {
      const token = await getAccessToken();

      if (!token && authConfig?.entra_auth_enabled) {
        setLoading(false);
        return;
      }

      const headers = {
        "Content-Type": "application/json",
      };

      if (token) {
        headers.Authorization = `Bearer ${token}`;
      }

      const response = await fetch(`${API_BASE}/demo/run`, {
        method: "POST",
        headers,
        body: JSON.stringify({ question, timeframe }),
      });

      if (!response.ok) {
        const text = await response.text();
        throw new Error(text);
      }

      const data = await response.json();
      setResult(data);
    } catch (error) {
      setResult({
        answer: `Request failed.\n\n${error.message}`,
        facts: {},
        agent_steps: [],
      });
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="container">

      {/* HERO */}
      <header className="hero">
        <div>
          <p className="eyebrow">DFW Airport Technical Exploration</p>
          <h1>
            Multi Agent Operations Reporting with Foundry,
            Document Intelligence, and Entra ID
          </h1>
        </div>

        <div className="heroPanel">
          <label>Ask the operations assistant</label>
          <textarea
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />

          <div className="controls">
            <select
              value={timeframe}
              onChange={(e) => setTimeframe(e.target.value)}
            >
              <option value="hourly">Hourly</option>
              <option value="daily">Daily</option>
            </select>

            <button
              onClick={runDemo}
              disabled={loading || !account}
            >
              {loading ? "Running..." : "Run Multi Agent Demo"}
            </button>
          </div>
        </div>
      </header>

      {/* AUTH */}
      <section className="auth">
        <button onClick={signIn}>
          Sign in with Microsoft
        </button>

        {account && (
          <p>Signed in as {account.username}</p>
        )}
      </section>

      {/* RESULTS */}
      {result && (
        <section className="results">

          <h2>Grounded Operational Answer</h2>

          <div className="card">
            <h3>{timeframe}</h3>
            <p style={{ whiteSpace: "pre-line" }}>
              {result.answer}
            </p>
          </div>

          <h3>Foundry Style Observability</h3>
          <p>{result.agent_steps?.length || 0} traced steps</p>

          <div className="steps">
            {result.agent_steps?.map((step, i) => (
              <div key={i} className="step">
                <strong>{step.name}</strong>
                <p>{step.output}</p>
              </div>
            ))}
          </div>

          <h3>Structured Facts Sent To Foundry Report Agent</h3>

          <pre>
            {JSON.stringify(result.facts, null, 2)}
          </pre>

        </section>
      )}
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);