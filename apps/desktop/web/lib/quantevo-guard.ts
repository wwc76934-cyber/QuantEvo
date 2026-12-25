/**
 * Desktop mode restrictions. A research task needs no shell, terminal, package install or
 * arbitrary file writes, so those routes are closed and the page needs the launch secret.
 */
export const QE_COOKIE = "qe_access";

export function isDesktop(): boolean {
  return !!process.env.QUANTEVO_ACCESS;
}

/** True when this API call would give the page coding-agent powers. */
export function isBlockedInDesktop(pathname: string, method: string): boolean {
  if (/^\/api\/(terminal|app-update|html-preview|http-proxy)(\/|$)/.test(pathname)) return true;
  if (method === "GET" || method === "HEAD") return false;
  return /^\/api\/(worktrees|open-in-explorer|plugins|skills|mcp|auth|models-config|subagents|project-trust|tools)(\/|$)/.test(pathname);
}
