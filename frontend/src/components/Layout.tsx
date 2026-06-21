import { ReactNode } from "react";

export function Layout({ children }: { children: ReactNode }) {
  return <main className="min-h-screen px-4 py-8">{children}</main>;
}
