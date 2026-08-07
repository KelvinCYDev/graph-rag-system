import "./globals.css";

export const metadata = {
  title: "Graph RAG System",
  description: "Knowledge Graph + Vector Search for Documents",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="bg-slate-900 text-gray-100 min-h-screen">
        {children}
      </body>
    </html>
  );
}
