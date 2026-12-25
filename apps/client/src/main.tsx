import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./styles/index.css";

class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { error: Error | null }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { error: null };
  }
  static getDerivedStateFromError(error: Error) {
    return { error };
  }
  render() {
    if (this.state.error) {
      return (
        <div style={{ padding: 32, fontFamily: "system-ui, sans-serif", maxWidth: 680, margin: "40px auto" }}>
          <h2 style={{ fontSize: 18, fontWeight: 600, marginBottom: 8 }}>页面渲染异常</h2>
          <pre style={{ background: "#f4f3ee", padding: 14, borderRadius: 8, overflow: "auto", fontSize: 12 }}>
            {this.state.error.message}
            {"\n"}
            {this.state.error.stack}
          </pre>
          <button
            type="button"
            onClick={() => {
              localStorage.removeItem("quantevo_ui01_nav_state");
              window.location.href = "/";
            }}
            style={{
              marginTop: 14,
              padding: "8px 14px",
              borderRadius: 8,
              border: "1px solid #d2cfc6",
              background: "#18181b",
              color: "#fff",
              cursor: "pointer",
            }}
          >
            重置导航状态并返回首页
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <ErrorBoundary>
      <App />
    </ErrorBoundary>
  </React.StrictMode>
);
