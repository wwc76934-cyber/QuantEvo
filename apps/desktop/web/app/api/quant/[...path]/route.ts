// Same-origin door to the local Python research service. The service token stays on the server side.
import type { NextRequest } from "next/server";

export const dynamic = "force-dynamic";

async function forward(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const base = process.env.QUANTEVO_SERVICE_URL;
  const token = process.env.QUANTEVO_TOKEN;
  if (!base || !token) return Response.json({ detail: "研究服务未启动" }, { status: 503 });
  const { path } = await context.params;
  if (path.some((part) => part === "." || part === ".." || part.includes("\\"))) {
    return Response.json({ detail: "bad path" }, { status: 400 });
  }
  const url = `${base}/api/${path.map(encodeURIComponent).join("/")}${request.nextUrl.search}`;
  const headers: Record<string, string> = { "x-quantevo-token": token };
  const type = request.headers.get("content-type");
  if (type) headers["content-type"] = type;
  try {
    const upstream = await fetch(url, {
      method: request.method,
      headers,
      body: request.method === "GET" || request.method === "HEAD" ? undefined : await request.arrayBuffer(),
      cache: "no-store",
    });
    const out = new Headers();
    for (const name of ["content-type", "content-disposition"]) {
      const value = upstream.headers.get(name);
      if (value) out.set(name, value);
    }
    return new Response(upstream.body, { status: upstream.status, headers: out });
  } catch {
    return Response.json({ detail: "研究服务无响应，正在尝试恢复。" }, { status: 503 });
  }
}

export { forward as GET, forward as POST, forward as PUT, forward as PATCH, forward as DELETE };
