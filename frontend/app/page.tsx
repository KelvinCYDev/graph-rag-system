"use client";

import { useState, useRef } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8001";

interface Entity {
  id: string;
  name: string;
  type: string;
  description?: string;
}

interface Relationship {
  id: string;
  source: string;
  target: string;
  type: string;
  description?: string;
}

interface GraphData {
  nodes: Entity[];
  edges: Relationship[];
}

export default function Home() {
  const [activeTab, setActiveTab] = useState<"upload" | "ask" | "graph">(
    "upload"
  );
  const [uploadedFiles, setUploadedFiles] = useState<string[]>([]);
  const [uploadStatus, setUploadStatus] = useState("");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [graphData, setGraphData] = useState<GraphData>({
    nodes: [],
    edges: [],
  });
  const [dragActive, setDragActive] = useState(false);
  const [clearConfirm, setClearConfirm] = useState(false);

  // Drag and drop handlers
  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFiles(e.dataTransfer.files);
    }
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    e.preventDefault();
    if (e.target.files && e.target.files[0]) {
      handleFiles(e.target.files);
    }
  };

  const handleFiles = async (files: FileList) => {
    setUploadStatus("Uploading...");
    setLoading(true);

    for (const file of Array.from(files)) {
      const formData = new FormData();
      formData.append("file", file);

      try {
        const response = await fetch(`${API_URL}/api/documents/upload`, {
          method: "POST",
          body: formData,
        });

        const result = await response.json();

        if (response.ok) {
          setUploadedFiles((prev) => [...prev, file.name]);
          setUploadStatus(
            `Uploaded: ${file.name} | Entities: ${result.entities_extracted} | Relationships: ${result.relationships_extracted}`
          );
        } else {
          setUploadStatus(`Error uploading ${file.name}: ${result.detail}`);
        }
      } catch (error) {
        setUploadStatus(`Error uploading ${file.name}: ${String(error)}`);
      }
    }

    setLoading(false);
  };

  // Handle question submission
  const handleAskQuestion = async () => {
    if (!question.trim()) return;

    setLoading(true);
    setAnswer(null);

    try {
      const response = await fetch(
        `${API_URL}/api/queries/ask?question=${encodeURIComponent(
          question
        )}&limit=5`,
        { method: "POST" }
      );

      const result = await response.json();

      if (response.ok) {
        setAnswer(result.answer);
      } else {
        setAnswer(`Error: ${result.detail}`);
      }
    } catch (error) {
      setAnswer(`Error: ${String(error)}`);
    }

    setLoading(false);
  };

  // Load graph data
  const loadGraph = async () => {
    setLoading(true);
    try {
      const response = await fetch(`${API_URL}/api/documents/graph?limit=100`);
      const data = await response.json();

      if (response.ok) {
        setGraphData({ nodes: data.nodes, edges: data.relationships });
      } else {
        setAnswer(`Error loading graph: ${data.detail}`);
      }
    } catch (error) {
      setAnswer(`Error loading graph: ${String(error)}`);
    }
    setLoading(false);
  };

  // Clear all data from Neo4j and ChromaDB
  const handleClearAll = async () => {
    if (!clearConfirm) return;

    setLoading(true);
    try {
      const response = await fetch(`${API_URL}/api/documents/clear`, {
        method: "DELETE",
      });

      const result = await response.json();

      if (response.ok) {
        setGraphData({ nodes: [], edges: [] });
        setClearConfirm(false);
      } else {
        setAnswer(`Error clearing data: ${result.detail}`);
      }
    } catch (error) {
      setAnswer(`Error clearing data: ${String(error)}`);
    }
    setLoading(false);
  };

  return (
    <div className="max-w-6xl mx-auto p-5">
      {/* Header */}
      <header className="text-center mb-8 py-5">
        <h1 className="text-3xl font-bold text-sky-400 mb-2">
          Graph RAG System
        </h1>
        <p className="text-gray-400 text-base">
          Knowledge Graph + Vector Search for Mining & Engineering Documents
        </p>
      </header>

      {/* Tabs */}
      <div className="flex gap-2.5 mb-5 border-b border-slate-700 pb-2.5">
        <button
          className={`px-5 py-2.5 rounded-lg cursor-pointer font-normal transition-colors ${
            activeTab === "upload"
              ? "bg-sky-400 text-slate-900 font-bold"
              : "text-gray-400 hover:text-gray-200"
          }`}
          onClick={() => setActiveTab("upload")}
        >
          Upload Documents
        </button>
        <button
          className={`px-5 py-2.5 rounded-lg cursor-pointer font-normal transition-colors ${
            activeTab === "graph"
              ? "bg-sky-400 text-slate-900 font-bold"
              : "text-gray-400 hover:text-gray-200"
          }`}
          onClick={() => {
            setActiveTab("graph");
            loadGraph();
          }}
        >
          View Graph ({graphData.nodes.length} nodes)
        </button>
        <button
          className={`px-5 py-2.5 rounded-lg cursor-pointer font-normal transition-colors ${
            activeTab === "ask"
              ? "bg-sky-400 text-slate-900 font-bold"
              : "text-gray-400 hover:text-gray-200"
          }`}
          onClick={() => setActiveTab("ask")}
        >
          Ask Questions
        </button>
      </div>

      {/* Upload Tab */}
      {activeTab === "upload" && (
        <div className="bg-slate-800 rounded-xl p-6 mb-5 border border-slate-700">
          <h2 className="text-xl font-bold mb-4 text-gray-100">
            Upload Documents
          </h2>
          <p className="text-gray-400 mb-4">
            Upload PDF, DOCX, XLSX, or TXT files. The system will extract
            entities and relationships using your local LLM model.
          </p>

          <div
            className={`border-2 border-dashed rounded-lg p-10 text-center cursor-pointer transition-all ${
              dragActive
                ? "border-sky-400 bg-slate-700"
                : "border-slate-600 hover:border-sky-400/50"
            }`}
            onDragEnter={handleDrag}
            onDragLeave={handleDrag}
            onDragOver={handleDrag}
            onDrop={handleDrop}
          >
            <input
              type="file"
              multiple
              accept=".pdf,.docx,.xlsx,.txt"
              onChange={handleChange}
              className="hidden"
              id="file-input"
            />
            <label htmlFor="file-input" className="cursor-pointer">
              <div>
                <p className="text-xl mb-2">
                  {dragActive
                    ? "Drop files here"
                    : "Click to select or drag and drop"}
                </p>
                <p className="text-slate-500">
                  Supported formats: PDF, DOCX, XLSX, TXT
                </p>
              </div>
            </label>
          </div>

          {uploadStatus && (
            <div className="mt-4 p-3 bg-slate-700 rounded-lg">
              {uploadStatus}
            </div>
          )}

          {uploadedFiles.length > 0 && (
            <div className="mt-4">
              <h3 className="mb-2 text-gray-100">
                Uploaded Files ({uploadedFiles.length}):
              </h3>
              {uploadedFiles.map((file, idx) => (
                <div
                  key={idx}
                  className="p-1.5 bg-slate-700 rounded mb-1 text-sm"
                >
                  {file}
                </div>
              ))}
            </div>
          )}

          <button
            className="px-6 py-2.5 bg-sky-400 text-slate-900 rounded-lg font-bold cursor-pointer mt-2.5 hover:bg-sky-300"
            onClick={loadGraph}
          >
            Refresh Graph View
          </button>
        </div>
      )}
      {/* Graph Tab */}
      {activeTab === "graph" && (
        <div className="bg-slate-800 rounded-xl p-6 mb-5 border border-slate-700">
          <h2 className="text-xl font-bold mb-4 text-gray-100">
            Knowledge Graph
          </h2>
          <p className="text-gray-400 mb-4">
            Entities and relationships extracted from your documents.
          </p>

          {graphData.nodes.length === 0 && !loading ? (
            <div className="text-center py-10">
              <p className="text-slate-500 mb-3">
                No graph data available. Upload some documents first.
              </p>
              <button
                className="px-6 py-2.5 bg-sky-400 text-slate-900 rounded-lg font-bold cursor-pointer hover:bg-sky-300"
                onClick={() => setActiveTab("upload")}
              >
                Go to Upload
              </button>
            </div>
          ) : (
            <>
              {/* Entities Table */}
              <h3 className="text-gray-100 mb-2">
                Entities ({graphData.nodes.length})
              </h3>
              <table className="w-full border-collapse mt-3">
                <thead>
                  <tr>
                    <th className="text-left p-2.5 bg-slate-700 text-gray-100 border-b-2 border-slate-600">
                      Name
                    </th>
                    <th className="text-left p-2.5 bg-slate-700 text-gray-100 border-b-2 border-slate-600">
                      Type
                    </th>
                    <th className="text-left p-2.5 bg-slate-700 text-gray-100 border-b-2 border-slate-600">
                      Description
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {graphData.nodes.map((node) => (
                    <tr key={node.id}>
                      <td className="p-2.5 border-b border-slate-700 text-gray-300">
                        {node.name}
                      </td>
                      <td className="p-2.5 border-b border-slate-700 text-sky-400">
                        {node.type}
                      </td>
                      <td className="p-2.5 border-b border-slate-700 text-gray-300">
                        {node.description || "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {/* Relationships Table */}
              {graphData.edges.length > 0 && (
                <>
                  <h3 className="text-gray-100 mt-6 mb-2">
                    Relationships ({graphData.edges.length})
                  </h3>
                  <table className="w-full border-collapse mt-3">
                    <thead>
                      <tr>
                        <th className="text-left p-2.5 bg-slate-700 text-gray-100 border-b-2 border-slate-600">
                          Source
                        </th>
                        <th className="text-left p-2.5 bg-slate-700 text-gray-100 border-b-2 border-slate-600">
                          Type
                        </th>
                        <th className="text-left p-2.5 bg-slate-700 text-gray-100 border-b-2 border-slate-600">
                          Target
                        </th>
                        <th className="text-left p-2.5 bg-slate-700 text-gray-100 border-b-2 border-slate-600">
                          Description
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      {graphData.edges.map((edge) => (
                        <tr key={edge.id}>
                          <td className="p-2.5 border-b border-slate-700 text-gray-300">
                            {edge.source}
                          </td>
                          <td className="p-2.5 border-b border-slate-700 text-amber-400">
                            {edge.type}
                          </td>
                          <td className="p-2.5 border-b border-slate-700 text-gray-300">
                            {edge.target}
                          </td>
                          <td className="p-2.5 border-b border-slate-700 text-gray-300">
                            {edge.description || "—"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>

                  {/* Simple ASCII-style visualization */}
                  <div className="mt-6 bg-slate-900 p-4 rounded-lg">
                    <h3 className="text-gray-100 mb-3 font-bold">
                      Relationship Map
                    </h3>
                    <pre className="text-slate-400 text-sm leading-relaxed">
                      {graphData.edges.map((edge) => (
                        <div key={edge.id}>
                          {edge.source} --[{edge.type}]{" --> "} {edge.target}
                        </div>
                      ))}
                    </pre>
                  </div>
                </>
              )}
            </>
          )}

          <div className="flex gap-3 mt-4">
            <button
              className="px-6 py-2.5 bg-sky-400 text-slate-900 rounded-lg font-bold cursor-pointer hover:bg-sky-300"
              onClick={loadGraph}
            >
              Refresh Graph
            </button>

            {!clearConfirm ? (
              <button
                className="px-6 py-2.5 bg-red-500 text-white rounded-lg font-bold cursor-pointer hover:bg-red-400"
                onClick={() => setClearConfirm(true)}
              >
                Clear All Data
              </button>
            ) : (
              <div className="flex items-center gap-2">
                <span className="text-red-400 text-sm font-bold">
                  Are you sure?
                </span>
                <button
                  className="px-4 py-2 bg-red-600 text-white rounded-lg font-bold cursor-pointer hover:bg-red-500"
                  onClick={handleClearAll}
                >
                  Confirm Clear
                </button>
                <button
                  className="px-4 py-2 bg-slate-600 text-gray-200 rounded-lg font-bold cursor-pointer hover:bg-slate-500"
                  onClick={() => setClearConfirm(false)}
                >
                  Cancel
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Ask Tab */}
      {activeTab === "ask" && (
        <div className="bg-slate-800 rounded-xl p-6 mb-5 border border-slate-700">
          <h2 className="text-xl font-bold mb-4 text-gray-100">
            Ask Questions
          </h2>
          <p className="text-gray-400 mb-4">
            Ask questions about your uploaded documents. The system uses both
            vector search (ChromaDB) and knowledge graph (Neo4j) to provide
            comprehensive answers.
          </p>

          <input
            type="text"
            placeholder="e.g., What equipment is used in open-pit mining?"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            className="w-full p-3 bg-slate-900 border border-slate-600 rounded-lg text-gray-100 text-base"
          />

          <button
            className={`w-full mt-3 px-6 py-2.5 bg-sky-400 text-slate-900 rounded-lg font-bold cursor-pointer ${
              loading || !question.trim()
                ? "opacity-50 cursor-not-allowed"
                : "hover:bg-sky-300"
            }`}
            onClick={handleAskQuestion}
            disabled={loading || !question.trim()}
          >
            {loading ? "Searching..." : "Ask Question"}
          </button>

          {answer && (
            <div className="bg-slate-900 rounded-lg p-4 mt-4 whitespace-pre-wrap leading-relaxed">
              <h3 className="text-sky-400 mb-3 font-bold">Answer:</h3>
              {answer}
            </div>
          )}
        </div>
      )}

      {/* Footer */}
      <footer className="text-center py-5 text-slate-600">
        <p>Graph RAG System | Neo4j + ChromaDB + LLM</p>
      </footer>
    </div>
  );
}
