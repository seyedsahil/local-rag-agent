const {useEffect, useRef, useState} = React;

/*
  Serve these files from FastAPI:
    http://127.0.0.1:8000

  Required backend endpoints:
    GET  /
    GET  /styles.css
    GET  /app.js
    POST /login
    POST /ask/stream

  /login expects:
    {
      "username": "alice",
      "password": "alice123"
    }

  /ask/stream expects:
    {
      "username": "alice",
      "password": "alice123",
      "question": "Explain Kafka partitions",
      "top_k": 5
    }
*/

const LOGIN_URL = "/login";
const ASK_STREAM_URL = "/ask/stream";

function App() {
    const [user, setUser] = useState(null);

    const [loginUsername, setLoginUsername] = useState("");
    const [loginPassword, setLoginPassword] = useState("");
    const [loginError, setLoginError] = useState("");
    const [loginLoading, setLoginLoading] = useState(false);

    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState("");
    const [loading, setLoading] = useState(false);
    const [topK, setTopK] = useState(5);

    const bottomRef = useRef(null);

    useEffect(() => {
        bottomRef.current?.scrollIntoView({behavior: "smooth"});
    }, [messages, loading]);

    function buildConversationHistory() {
        return messages
            .filter((message) => message.role === "user" || message.role === "assistant")
            .slice(-6)
            .map((message) => ({
                role: message.role,
                content: message.content
            }));
    }

    async function handleLogin(event) {
        event.preventDefault();

        const username = loginUsername.trim();
        const password = loginPassword.trim();

        if (!username || !password || loginLoading) return;

        setLoginError("");
        setLoginLoading(true);

        try {
            const response = await fetch(LOGIN_URL, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    username,
                    password
                })
            });

            if (!response.ok) {
                const errorText = await response.text();
                let message = "Invalid username or password";

                try {
                    const parsed = JSON.parse(errorText);
                    message = parsed.detail || message;
                } catch (_) {
                }

                throw new Error(message);
            }

            const data = await response.json();

            setUser({
                username,
                password,
                role: data.role
            });

            setMessages([]);
            setInput("");
        } catch (error) {
            setLoginError(error.message || "Login failed");
        } finally {
            setLoginLoading(false);
        }
    }

    function handleLogout() {
        setUser(null);
        setMessages([]);
        setInput("");
        setLoginPassword("");
        setLoginError("");
    }

    async function sendMessage(questionText) {
        const question = (questionText ?? input).trim();

        if (!question || loading || !user) return;

        const selectedTopK = Number(topK);

        const userMessage = {
            id: crypto.randomUUID(),
            role: "user",
            content: question,
            createdAt: new Date().toLocaleTimeString(),
            topK: selectedTopK
        };

        setMessages((prev) => [...prev, userMessage]);
        setInput("");
        setLoading(true);

        try {
            const response = await fetch(ASK_STREAM_URL, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    username: user.username,
                    password: user.password,
                    question,
                    top_k: selectedTopK,
                    conversation_history: buildConversationHistory()
                })
            });

            if (!response.ok) {
                const errorText = await response.text();
                throw new Error(`HTTP ${response.status}: ${errorText}`);
            }

            if (!response.body) {
                throw new Error("Streaming response body is not available in this browser.");
            }

            const assistantMessageId = crypto.randomUUID();

            setMessages((prev) => [
                ...prev,
                {
                    id: assistantMessageId,
                    role: "assistant",
                    content: "",
                    createdAt: new Date().toLocaleTimeString(),
                    topK: selectedTopK
                }
            ]);

            const reader = response.body.getReader();
            const decoder = new TextDecoder();

            while (true) {
                const {value, done} = await reader.read();

                if (done) {
                    break;
                }

                const chunk = decoder.decode(value, {stream: true});

                setMessages((prev) =>
                    prev.map((message) =>
                        message.id === assistantMessageId
                            ? {
                                ...message,
                                content: message.content + chunk
                            }
                            : message
                    )
                );
            }
        } catch (error) {
            setMessages((prev) => [
                ...prev,
                {
                    id: crypto.randomUUID(),
                    role: "error",
                    content:
                        "Could not stream from the local API. Make sure FastAPI is running and these files are served from the same server.\n\n" +
                        error.message,
                    createdAt: new Date().toLocaleTimeString()
                }
            ]);
        } finally {
            setLoading(false);
        }
    }

    function handleKeyDown(event) {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            sendMessage();
        }
    }

    const quickPrompts = [
        "Explain Kafka partitions",
        "What is Redis persistence?",
        "Explain zero-copy transfer",
        "What is RAG?"
    ];

    if (!user) {
        return (
            <div className="page">
                <div className="login-shell">
                    <header className="header">
                        <div>
                            <h1>Login</h1>
                            <p>Sign in to access your role-based local RAG assistant</p>
                        </div>
                    </header>

                    <form className="login-form" onSubmit={handleLogin}>
                        <div className="field">
                            <label htmlFor="username">Username</label>
                            <input
                                id="username"
                                value={loginUsername}
                                placeholder="Enter username"
                                autoComplete="username"
                                onChange={(event) => setLoginUsername(event.target.value)}
                            />
                        </div>

                        <div className="field">
                            <label htmlFor="password">Password</label>
                            <input
                                id="password"
                                value={loginPassword}
                                placeholder="Enter password"
                                type="password"
                                autoComplete="current-password"
                                onChange={(event) => setLoginPassword(event.target.value)}
                            />
                        </div>

                        {loginError && (
                            <div className="login-error">
                                {loginError}
                            </div>
                        )}

                        <button
                            className="login-button"
                            type="submit"
                            disabled={
                                loginLoading ||
                                !loginUsername.trim() ||
                                !loginPassword.trim()
                            }
                        >
                            {loginLoading ? "Logging in..." : "Login"}
                        </button>

                        <div className="login-help">
                            <strong>Demo users</strong>
                            <br/>
                            <code>alice / alice123</code> → ai-engineer
                            <br/>
                            <code>bob / bob123</code> → systems-engineer
                        </div>
                    </form>
                </div>
            </div>
        );
    }

    return (
        <div className="page">
            <div className="chat-shell">
                <header className="header">
                    <div>
                        <h1>Local Markdown RAG Chat</h1>
                        <p>Talk to your local FastAPI + Qdrant + Ollama assistant</p>
                    </div>

                    <div className="status">
                        <span className="role-pill">{user.role}</span>
                        <br/>
                        {user.username}
                        <br/>
                        API: <code>{ASK_STREAM_URL}</code>
                        <br/>
                        <button className="logout-btn" onClick={handleLogout}>
                            Logout
                        </button>
                    </div>
                </header>

                <section className="controls">
                    <div className="control-group">
                        <label className="control-label" htmlFor="context-depth">
                            Context Depth
                        </label>
                        <select
                            id="context-depth"
                            value={topK}
                            onChange={(event) => setTopK(Number(event.target.value))}
                            disabled={loading}
                        >
                            <option value="3">Focused — 3 chunks</option>
                            <option value="5">Balanced — 5 chunks</option>
                            <option value="8">Broader — 8 chunks</option>
                            <option value="10">Deep — 10 chunks</option>
                            <option value="15">Very Deep — 15 chunks</option>
                        </select>
                        <div className="control-help">
                            Controls how many relevant document chunks are sent to the model.
                        </div>
                    </div>
                </section>

                <main className="messages">
                    {messages.length === 0 && (
                        <div className="empty">
                            <h2>Ask your local docs</h2>
                            <p>
                                You are logged in as <strong>{user.role}</strong>. The backend
                                should retrieve only chunks allowed for this role.
                            </p>

                            <div className="quick-prompts">
                                {quickPrompts.map((prompt) => (
                                    <button
                                        key={prompt}
                                        className="chip"
                                        onClick={() => sendMessage(prompt)}
                                    >
                                        {prompt}
                                    </button>
                                ))}
                            </div>
                        </div>
                    )}

                    {messages.map((message) => (
                        <div key={message.id} className={`message ${message.role}`}>
                            <div className="bubble">{message.content}</div>

                            <div className="meta">
                                {message.createdAt}
                                {message.topK ? ` · Context Depth: ${message.topK} chunks` : ""}
                            </div>
                        </div>
                    ))}

                    {loading && (
                        <div className="message assistant">
                            <div className="bubble">Thinking and writing response...</div>
                        </div>
                    )}

                    <div ref={bottomRef}/>
                </main>

                <footer className="composer">
          <textarea
              value={input}
              placeholder="Ask something from your Markdown docs..."
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={handleKeyDown}
          />

                    <button disabled={loading || !input.trim()} onClick={() => sendMessage()}>
                        {loading ? "Wait" : "Send"}
                    </button>
                </footer>
            </div>
        </div>
    );
}

ReactDOM.createRoot(document.getElementById("root")).render(<App/>);
