import React, { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import { Check, Copy } from "lucide-react";

function CodeBlock({ children, className }: { children: React.ReactNode; className?: string }) {
  const [copied, setCopied] = useState(false);
  const text = String(children || "").replace(/\n$/, "");
  const lang = className?.replace("language-", "") || "";

  const handleCopy = () => {
    navigator.clipboard?.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1600);
  };

  return (
    <div className="relative group my-3 rounded-lg overflow-hidden" style={{ border: "1px solid var(--border-subtle)", background: "var(--bg-subtle)" }}>
      <div className="flex items-center justify-between px-3 py-1.5 text-[11.5px]" style={{ borderBottom: "1px solid var(--border-subtle)", color: "var(--text-muted)" }}>
        <span className="font-mono-code uppercase tracking-wider">{lang || "code"}</span>
        <button
          type="button"
          onClick={handleCopy}
          className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded hover:opacity-80 cursor-pointer transition-opacity"
          style={{ color: "var(--text-secondary)" }}
        >
          {copied ? <Check size={12} /> : <Copy size={12} />}
          <span>{copied ? "已复制" : "复制"}</span>
        </button>
      </div>
      <pre className="!m-0 !border-0 !rounded-none !bg-transparent p-3.5 overflow-x-auto">
        <code className="font-mono-code text-[12.5px] leading-relaxed">{text}</code>
      </pre>
    </div>
  );
}

export function MarkdownView({ content, className = "" }: { content: string; className?: string }) {
  return (
    <div className={`qe-prose ${className}`}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm, remarkMath]}
        rehypePlugins={[rehypeKatex]}
        components={{
          code(props) {
            const { children, className: cls, ...rest } = props;
            const isBlock = Boolean(cls) || String(children).includes("\n");
            if (isBlock) {
              return <CodeBlock className={cls}>{children}</CodeBlock>;
            }
            return (
              <code className={cls} {...rest}>
                {children}
              </code>
            );
          },
          table({ children }) {
            return (
              <div className="overflow-x-auto my-3">
                <table>{children}</table>
              </div>
            );
          },
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
