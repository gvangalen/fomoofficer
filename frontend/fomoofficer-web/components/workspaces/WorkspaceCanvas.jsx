"use client";

export default function WorkspaceCanvas({ children, className = "" }) {
  return (
    <main className={`min-h-[calc(100vh-4rem)] px-4 lg:px-10 h-auto overflow-visible ${className}`}>
      {children}
    </main>
  );
}
