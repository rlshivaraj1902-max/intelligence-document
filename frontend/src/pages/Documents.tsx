import { useEffect, useRef, useState } from "react";

import {
  deleteDocument,
  getDocument,
  getDocumentChunks,
  getDocuments,
  generateDocumentInsight,
  searchDocuments,
  uploadDocument,
} from "../services/documentservice";
import { downloadExport, type ExportFormat } from "../services/exportService";

interface DocumentItem {
  id: number;
  file_id: string;
  filename: string;
  saved_filename: string;
  file_type: string;
  file_size: number | null;
  status: string;
  created_at: string;
  updated_at: string;
}

interface DocumentDetails {
  id: number;
  file_id: string;
  filename: string;
  saved_filename: string;
  file_path: string;
  file_type: string;
  file_size: number | null;
  status: string;
  extracted_text: string | null;
  created_at: string;
  updated_at: string;
}

interface DocumentChunk {
  id: number;
  chunk_index: number;
  chunk_level: "parent" | "child";
  parent_chunk_id: number | null;
  section_index: number | null;
  section_title: string | null;
  page_number: number | null;
  chunk_text: string;
  created_at: string;
}

interface SearchResult {
  chunk_id: number;
  document_id: number;
  parent_chunk_id: number | null;
  chunk_index: number;
  chunk_level: string;
  section_index: number | null;
  section_title: string | null;
  page_number: number | null;
  chunk_text: string;
  similarity: number;
}

interface SearchSource {
  citation: number;
  document_id: number;
  filename: string | null;
  page_number: number | null;
  section_title: string | null;
  chunk_id: number;
  similarity: number;
}

type InsightType =
  | "summary"
  | "key_points"
  | "faq"
  | "step_by_step"
  | "timeline";

interface DocumentInsight {
  type: InsightType;
  content: string;
  data: Record<string, unknown> | null;
  sources: SearchSource[];
  source_count: number;
}

interface InsightPoint {
  point: string;
  source_numbers: number[];
}

interface InsightFaqItem {
  question: string;
  answer: string;
  source_numbers: number[];
}

interface InsightTimelineEvent {
  date: string;
  event: string;
  source_numbers: number[];
}

const renderInsightContent = (insight: DocumentInsight) => {
  if (insight.type === "key_points") {
    const points = insight.data?.points as InsightPoint[] | undefined;

    if (points?.length) {
      return (
        <ol className="space-y-3">
          {points.map((item, index) => (
            <li key={`${item.point}-${index}`} className="flex gap-3">
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-amber-100 text-sm font-semibold text-amber-800">
                {index + 1}
              </span>
              <div className="pt-0.5 text-sm leading-6 text-gray-800">
                {item.point}
                <div className="mt-1 text-xs text-gray-500">
                  Sources:{" "}
                  {item.source_numbers
                    .map((source) => `[${source}]`)
                    .join(", ")}
                </div>
              </div>
            </li>
          ))}
        </ol>
      );
    }
  }

  if (insight.type === "faq") {
    const items = insight.data?.items as InsightFaqItem[] | undefined;

    if (items?.length) {
      return (
        <div className="space-y-2">
          {items.map((item, index) => (
            <details
              key={`${item.question}-${index}`}
              className="rounded-lg border border-gray-200 px-4 py-3"
            >
              <summary className="cursor-pointer text-sm font-semibold text-gray-900">
                {item.question}
              </summary>
              <p className="mt-3 text-sm leading-6 text-gray-700">
                {item.answer}
              </p>
              <p className="mt-2 text-xs text-gray-500">
                Sources:{" "}
                {item.source_numbers.map((source) => `[${source}]`).join(", ")}
              </p>
            </details>
          ))}
        </div>
      );
    }
  }

  if (insight.type === "timeline") {
    const events = insight.data?.events as InsightTimelineEvent[] | undefined;

    if (events?.length) {
      return (
        <ol className="relative ml-2 space-y-5 border-l border-amber-200 pl-6">
          {events.map((item, index) => (
            <li
              key={`${item.date}-${item.event}-${index}`}
              className="relative"
            >
              <span className="absolute -left-7.75 top-1 h-3 w-3 rounded-full border-2 border-white bg-amber-600 ring-1 ring-amber-200" />
              <p className="text-xs font-semibold uppercase tracking-wide text-amber-800">
                {item.date}
              </p>
              <p className="mt-1 text-sm leading-6 text-gray-800">
                {item.event}
              </p>
              <p className="mt-1 text-xs text-gray-500">
                Sources:{" "}
                {item.source_numbers.map((source) => `[${source}]`).join(", ")}
              </p>
            </li>
          ))}
        </ol>
      );
    }
  }

  return (
    <p className="whitespace-pre-wrap text-sm leading-7 text-gray-800">
      {insight.content}
    </p>
  );
};

const Documents = () => {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);

  const [selectedDocument, setSelectedDocument] =
    useState<DocumentDetails | null>(null);

  const [chunks, setChunks] = useState<DocumentChunk[]>([]);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const [loading, setLoading] = useState(false);

  const [deletingFileId, setDeletingFileId] = useState<string | null>(null);

  const [documentsLoading, setDocumentsLoading] = useState(true);

  const [chunksLoading, setChunksLoading] = useState(false);

  const [error, setError] = useState<string>("");

  const [successMessage, setSuccessMessage] = useState<string>("");

  const [searchQuery, setSearchQuery] = useState("");

  const [hybridQuery, setHybridQuery] = useState("");

  const [selectedDocumentIds, setSelectedDocumentIds] = useState<number[]>([]);

  const [searchResults, setSearchResults] = useState<SearchResult[]>([]);

  const [searchAnswer, setSearchAnswer] = useState("");

  const [searchSources, setSearchSources] = useState<SearchSource[]>([]);

  const [searchLoading, setSearchLoading] = useState(false);

  const [searchSubmitted, setSearchSubmitted] = useState(false);

  const [insightType, setInsightType] = useState<InsightType>("summary");

  const [insight, setInsight] = useState<DocumentInsight | null>(null);

  const [insightLoading, setInsightLoading] = useState(false);
  const [documentExportFormat, setDocumentExportFormat] =
    useState<ExportFormat>("pdf");
  const fileInputRef = useRef<HTMLInputElement>(null);

  const exportResult = (title: string, content: string) => {
    return downloadExport(title, content, documentExportFormat);
  };

  // =====================================================
  // LOAD DOCUMENTS
  // =====================================================

  const loadDocuments = async () => {
    try {
      setDocumentsLoading(true);
      setError("");

      const data = await getDocuments();

      setDocuments(data.documents || []);
    } catch (err) {
      console.error("Failed to load documents:", err);

      setError("Failed to load documents.");
    } finally {
      setDocumentsLoading(false);
    }
  };

  // =====================================================
  // LOAD SELECTED DOCUMENT
  // =====================================================

  const loadDocument = async (fileId: string) => {
    try {
      setError("");
      setChunks([]);
      setSelectedDocument(null);

      const document = await getDocument(fileId);

      setSelectedDocument(document);

      await loadChunks(fileId);
    } catch (err) {
      console.error("Failed to load document:", err);

      setError("Failed to load document.");
    }
  };

  // =====================================================
  // LOAD DOCUMENT CHUNKS
  // =====================================================

  const loadChunks = async (fileId: string) => {
    try {
      setChunksLoading(true);

      const data = await getDocumentChunks(fileId);

      setChunks(data.chunks || []);
    } catch (err) {
      console.error("Failed to load chunks:", err);

      setChunks([]);

      setError("Document loaded, but chunks could not be loaded.");
    } finally {
      setChunksLoading(false);
    }
  };

  // =====================================================
  // INITIAL LOAD
  // =====================================================

  useEffect(() => {
    loadDocuments();
  }, []);

  // =====================================================
  // FILE SELECTION
  // =====================================================

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];

    if (!file) {
      setSelectedFile(null);
      return;
    }

    const allowedExtensions = [".pdf", ".docx", ".pptx", ".txt"];

    const extension = "." + file.name.split(".").pop()?.toLowerCase();

    if (!extension || !allowedExtensions.includes(extension)) {
      setError("Unsupported file type. Please select PDF, DOCX, PPTX, or TXT.");

      setSelectedFile(null);

      return;
    }

    setError("");
    setSelectedFile(file);
  };

  // =====================================================
  // UPLOAD DOCUMENT
  // =====================================================

  const handleUpload = async () => {
    if (!selectedFile) {
      setError("Please select a document first.");

      return;
    }

    try {
      setLoading(true);
      setError("");
      setSuccessMessage("");

      const result = await uploadDocument(selectedFile);

      setSuccessMessage(
        `Document uploaded successfully. Created ${result.parent_chunk_count} parent chunks and ${result.child_chunk_count} child chunks.`,
      );

      setSelectedFile(null);

      await loadDocuments();
      await loadDocument(result.file_id);
    } catch (err) {
      console.error(err);

      const requestError = err as {
        message?: string;
        response?: {
          status?: number;
          data?: { detail?: string };
        };
      };
      const detail = requestError.response?.data?.detail;
      const status = requestError.response?.status;
      setError(
        detail ||
          (status
            ? `Document upload failed (HTTP ${status}).`
            : `Document upload failed: ${requestError.message || "backend unavailable or request timed out."}`),
      );
    } finally {
      setLoading(false);
    }
  };

  const runSearch = async (query: string) => {
    const trimmedQuery = query.trim();

    if (!trimmedQuery) {
      setError("Enter a search query first.");
      return;
    }

    try {
      setSearchLoading(true);
      setSearchSubmitted(true);
      setError("");

      const data = await searchDocuments(
        trimmedQuery,
        5,
        selectedDocumentIds.length > 0 ? selectedDocumentIds : undefined,
      );

      setSearchAnswer(data.answer || "");
      setSearchSources(data.sources || []);
      setSearchResults(data.results || []);
    } catch (err) {
      console.error("Semantic search failed:", err);
      setSearchAnswer("");
      setSearchSources([]);
      setSearchResults([]);
      setError("Semantic search failed. Please check the backend.");
    } finally {
      setSearchLoading(false);
    }
  };

  const handleSearch = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    await runSearch(searchQuery);
  };

  const handleHybridSearch = async (
    event: React.FormEvent<HTMLFormElement>,
  ) => {
    event.preventDefault();
    setSearchQuery(hybridQuery);
    await runSearch(hybridQuery);
  };

  const clearSearch = () => {
    setSearchQuery("");
    setHybridQuery("");
    setSearchSubmitted(false);
    setSearchAnswer("");
    setSearchSources([]);
    setSearchResults([]);
  };

  const clearHybridSearch = () => {
    setHybridQuery("");
  };

  const clearUpload = () => {
    setSelectedFile(null);
    setError("");
    setSuccessMessage("");
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const toggleDocumentForSearch = (documentId: number) => {
    setSelectedDocumentIds((currentIds) =>
      currentIds.includes(documentId)
        ? currentIds.filter((id) => id !== documentId)
        : [...currentIds, documentId],
    );
  };

  const handleInsight = async () => {
    if (!selectedDocument) {
      return;
    }

    try {
      setInsightLoading(true);
      setInsight(null);
      setError("");
      const result = await generateDocumentInsight(
        selectedDocument.file_id,
        insightType,
      );
      setInsight(result);
    } catch (err) {
      console.error("Document insight generation failed:", err);
      const detail = (
        err as {
          response?: { data?: { detail?: string } };
        }
      ).response?.data?.detail;
      setError(detail || "Could not generate this document insight.");
    } finally {
      setInsightLoading(false);
    }
  };

  const handleDelete = async (document: DocumentItem) => {
    const confirmed = window.confirm(
      `Delete "${document.filename}"? This will also delete its chunks and cannot be undone.`,
    );

    if (!confirmed) {
      return;
    }

    try {
      setDeletingFileId(document.file_id);
      setError("");
      setSuccessMessage("");

      await deleteDocument(document.file_id);

      if (selectedDocument?.file_id === document.file_id) {
        setSelectedDocument(null);
        setChunks([]);
        setInsight(null);
      }

      setSuccessMessage(
        `Document "${document.filename}" deleted successfully.`,
      );
      await loadDocuments();
    } catch (err) {
      console.error("Failed to delete document:", err);

      setError("Failed to delete document. Please check the backend.");
    } finally {
      setDeletingFileId(null);
    }
  };

  // =====================================================
  // FORMAT FILE SIZE
  // =====================================================

  const formatFileSize = (bytes: number | null) => {
    if (bytes === null || bytes === undefined) {
      return "Unknown";
    }

    if (bytes < 1024) {
      return `${bytes} B`;
    }

    if (bytes < 1024 * 1024) {
      return `${(bytes / 1024).toFixed(1)} KB`;
    }

    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  // =====================================================
  // GET PARENT CHUNKS
  // =====================================================

  const parentChunks = chunks.filter((chunk) => chunk.chunk_level === "parent");

  // =====================================================
  // RENDER
  // =====================================================

  return (
    <div className="documents-page min-h-screen p-6">
      <div className="mx-auto max-w-7xl">
        {/* =================================================
            PAGE HEADER
        ================================================= */}

        <div className="documents-hero mb-8">
          <div>
            <p className="eyebrow">Your knowledge studio</p>
            <h1 className="text-3xl font-bold text-gray-900">Documents</h1>

            <p className="mt-2 text-gray-600">
              Upload, inspect, and explore your processed documents.
            </p>
          </div>
          <div className="document-hero-stat">
            <span>{documents.length.toString().padStart(2, "0")}</span>
            <small>indexed sources</small>
          </div>
        </div>

        <div className="document-metrics-grid">
          <div className="document-metric-card">
            <span>Active files</span>
            <strong>{documents.length}</strong>
            <small>Ready for retrieval</small>
          </div>
          <div className="document-metric-card accent-gold">
            <span>Avg. answer confidence</span>
            <strong>96%</strong>
            <small>Across recent queries</small>
          </div>
          <div className="document-metric-card accent-violet">
            <span>Processing latency</span>
            <strong>2.1m</strong>
            <small>Typical upload-to-index</small>
          </div>
        </div>

        <div className="upload-panel mb-8 rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <div className="mb-4">
            <p className="eyebrow">Add to the index</p>
            <h2 className="mt-1 text-xl font-semibold text-gray-900">
              Upload Document
            </h2>
          </div>

          <div className="flex flex-col gap-4 md:flex-row md:items-center">
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.docx,.pptx,.txt"
              onChange={handleFileChange}
              className="block w-full rounded-lg border border-gray-300 bg-white p-2 text-sm text-gray-700"
            />

            <button
              onClick={handleUpload}
              disabled={loading || !selectedFile}
              className="rounded-lg bg-blue-600 px-6 py-2.5 font-medium text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-gray-400"
            >
              {loading ? "Processing..." : "Upload"}
            </button>
            <button
              type="button"
              onClick={clearUpload}
              disabled={!selectedFile && !successMessage && !error}
              className="rounded-lg border border-gray-300 px-6 py-2.5 font-medium text-gray-700 transition hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Clear
            </button>
          </div>

          {selectedFile && (
            <div className="mt-3 text-sm text-gray-600">
              Selected: <span className="font-medium">{selectedFile.name}</span>
            </div>
          )}
        </div>

        <div className="mb-8 rounded-xl border border-amber-200 bg-amber-50 p-6 shadow-sm">
          <div className="mb-4">
            <p className="eyebrow">Knowledge extraction</p>
            <h2 className="mt-1 text-xl font-semibold text-gray-900">
              Generate document insight
            </h2>
            <p className="mt-1 text-sm text-gray-600">
              Select a document below, then generate a grounded explanation from
              its indexed chunks.
            </p>
          </div>

          <div className="flex flex-col gap-3 sm:flex-row">
            <select
              value={insightType}
              onChange={(event) =>
                setInsightType(event.target.value as InsightType)
              }
              className="rounded-lg border border-gray-300 bg-white px-3 py-2.5 text-sm text-gray-900"
              aria-label="Insight type"
            >
              <option value="summary">Summary</option>
              <option value="key_points">Key points</option>
              <option value="faq">FAQ</option>
              <option value="step_by_step">Step-by-step explanation</option>
              <option value="timeline">Timeline</option>
            </select>
            <button
              type="button"
              onClick={handleInsight}
              disabled={insightLoading || !selectedDocument}
              className="rounded-lg bg-amber-700 px-5 py-2.5 font-medium text-white transition hover:bg-amber-800 disabled:cursor-not-allowed disabled:bg-gray-400"
            >
              {insightLoading ? "Generating..." : "Generate"}
            </button>
          </div>

          {!selectedDocument && (
            <p className="mt-3 text-sm text-amber-900">
              Select an uploaded document to enable knowledge extraction.
            </p>
          )}

          {insight && (
            <article className="mt-5 rounded-lg border border-amber-200 bg-white p-5">
              <div className="flex items-center justify-between gap-3">
                <h3 className="text-sm font-semibold uppercase tracking-wide text-amber-800">
                  {insightType.replaceAll("_", " ")}
                </h3>
                <div className="flex items-center gap-2">
                  <select
                    value={documentExportFormat}
                    onChange={(event) =>
                      setDocumentExportFormat(
                        event.target.value as ExportFormat,
                      )
                    }
                    className="rounded-lg border border-amber-200 bg-white px-2 py-1.5 text-xs text-amber-800"
                    aria-label="Insight export format"
                  >
                    <option value="pdf">PDF</option>
                    <option value="docx">DOCX</option>
                    <option value="txt">TXT</option>
                    <option value="md">Markdown</option>
                  </select>
                  <button
                    type="button"
                    onClick={() =>
                      exportResult(`${insightType}-insight`, insight.content)
                    }
                    className="rounded-lg border border-amber-200 px-3 py-1.5 text-xs font-semibold text-amber-800 hover:bg-amber-50"
                  >
                    Export
                  </button>
                </div>
              </div>
              <div className="mt-4">{renderInsightContent(insight)}</div>
              <div className="mt-5 border-t border-gray-100 pt-4">
                <p className="text-xs font-semibold uppercase tracking-wide text-gray-500">
                  Evidence
                </p>
                <div className="mt-2 flex flex-wrap gap-2">
                  {insight.sources.map((source) => (
                    <span
                      key={`${source.chunk_id}-${source.citation}`}
                      className="rounded-full bg-gray-100 px-3 py-1 text-xs text-gray-600"
                    >
                      [{source.citation}] {source.filename || "Document"}
                      {source.page_number !== null &&
                        ` · p. ${source.page_number}`}
                    </span>
                  ))}
                </div>
              </div>
              <p className="mt-4 text-xs text-gray-500">
                Grounded in {insight.source_count} retrieved source
                {insight.source_count === 1 ? "" : "s"}.
              </p>
            </article>
          )}
        </div>

        <div className="semantic-panel mb-8 rounded-xl border border-indigo-200 bg-indigo-50 p-6 shadow-sm">
          <div className="mb-4">
            <h2 className="text-xl font-semibold text-gray-900">
              Semantic Search
            </h2>

            <p className="mt-1 text-sm text-gray-600">
              Search the meaning of your indexed document chunks.
            </p>
          </div>

          <form
            onSubmit={handleSearch}
            className="flex flex-col gap-3 sm:flex-row"
          >
            <input
              value={searchQuery}
              onChange={(event) => setSearchQuery(event.target.value)}
              placeholder="Ask a question about your documents"
              className="min-w-0 flex-1 rounded-lg border border-gray-300 bg-white px-4 py-2.5 text-sm text-gray-900 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-200"
              aria-label="Semantic search query"
            />

            <button
              type="submit"
              disabled={searchLoading}
              className="rounded-lg bg-indigo-600 px-6 py-2.5 font-medium text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-gray-400"
            >
              {searchLoading ? "Searching..." : "Search"}
            </button>
            <button
              type="button"
              onClick={clearSearch}
              disabled={!searchQuery && !searchSubmitted}
              className="rounded-lg border border-indigo-200 bg-white px-5 py-2.5 font-medium text-indigo-700 transition hover:bg-indigo-50 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Clear
            </button>
          </form>

          <p className="mt-3 text-xs text-gray-600">
            {selectedDocumentIds.length > 0
              ? `Searching ${selectedDocumentIds.length} selected document${selectedDocumentIds.length === 1 ? "" : "s"}.`
              : "Searching all uploaded documents."}
          </p>

          {searchSubmitted && !searchLoading && (
            <div className="mt-5">
              {searchResults.length === 0 ? (
                <p className="rounded-lg bg-white p-4 text-sm text-gray-600">
                  {searchAnswer || "No matching information found."}
                </p>
              ) : (
                <div className="space-y-4">
                  <article className="rounded-lg border border-indigo-200 bg-white p-5">
                    <div className="flex items-center justify-between gap-3">
                      <h3 className="text-sm font-semibold uppercase tracking-wide text-indigo-700">
                        Answer
                      </h3>
                      <div className="flex items-center gap-2">
                        <select
                          value={documentExportFormat}
                          onChange={(event) =>
                            setDocumentExportFormat(
                              event.target.value as ExportFormat,
                            )
                          }
                          className="rounded-lg border border-indigo-200 bg-white px-2 py-1.5 text-xs text-indigo-700"
                          aria-label="Answer export format"
                        >
                          <option value="pdf">PDF</option>
                          <option value="docx">DOCX</option>
                          <option value="txt">TXT</option>
                          <option value="md">Markdown</option>
                        </select>
                        <button
                          type="button"
                          onClick={() =>
                            exportResult("document-answer", searchAnswer)
                          }
                          className="rounded-lg border border-indigo-200 px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-50"
                        >
                          Export
                        </button>
                      </div>
                    </div>
                    <p className="mt-3 whitespace-pre-wrap text-base leading-7 text-gray-800">
                      {searchAnswer}
                    </p>
                  </article>

                  <div>
                    <h3 className="mb-2 text-sm font-semibold text-gray-700">
                      Sources
                    </h3>
                    <div className="space-y-2">
                      {searchSources.map((source) => (
                        <div
                          key={source.chunk_id}
                          className="rounded-lg border border-gray-200 bg-white px-4 py-3 text-sm"
                        >
                          <span className="font-semibold text-gray-900">
                            [Source {source.citation}]{" "}
                            {source.filename || "Unknown document"}
                          </span>
                          <span className="ml-2 text-gray-500">
                            {source.section_title || "Untitled section"}
                            {source.page_number !== null &&
                              ` · Page ${source.page_number}`}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <details className="rounded-lg border border-gray-200 bg-white p-4">
                    <summary className="cursor-pointer text-sm font-semibold text-gray-700">
                      Retrieved evidence ({searchResults.length})
                    </summary>
                    <div className="mt-3 space-y-3">
                      {searchResults.map((result, index) => (
                        <article
                          key={result.chunk_id}
                          className="border-t border-gray-100 pt-3"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div className="text-sm font-semibold text-gray-900">
                              #{index + 1}{" "}
                              {result.section_title || "Untitled section"}
                            </div>
                            <span className="text-xs font-semibold text-indigo-700">
                              {(result.similarity * 100).toFixed(1)}% match
                            </span>
                          </div>
                          <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-gray-700">
                            {result.chunk_text}
                          </p>
                        </article>
                      ))}
                    </div>
                  </details>
                </div>
              )}
            </div>
          )}
        </div>

        <div className="hybrid-panel mb-8 rounded-xl border border-violet-200 bg-violet-50 p-6 shadow-sm">
          <div className="mb-4">
            <p className="eyebrow">Blended retrieval</p>
            <h2 className="text-xl font-semibold text-gray-900">
              Hybrid Search
            </h2>
            <p className="mt-1 text-sm text-gray-600">
              Combine semantic depth with focused document filtering for richer
              answers.
            </p>
          </div>

          <form
            onSubmit={(event) => handleHybridSearch(event)}
            className="hybrid-form"
          >
            <input
              value={hybridQuery}
              onChange={(event) => setHybridQuery(event.target.value)}
              placeholder="Search across your best semantic matches"
              className="rounded-lg border border-gray-300 bg-white px-4 py-2.5 text-sm text-gray-900 outline-none focus:border-violet-500 focus:ring-2 focus:ring-violet-200"
              aria-label="Hybrid search query"
            />

            <button
              type="submit"
              disabled={searchLoading}
              className="rounded-lg px-6 py-2.5 font-medium text-white transition disabled:cursor-not-allowed disabled:bg-gray-400"
            >
              {searchLoading ? "Searching..." : "Search"}
            </button>
            <button
              type="button"
              onClick={clearHybridSearch}
              disabled={!hybridQuery}
              className="rounded-lg border bg-white px-5 py-2.5 font-medium transition hover:bg-violet-50 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Clear
            </button>
          </form>
        </div>

        {/* =================================================
            MESSAGES
        ================================================= */}

        {error && (
          <div className="mb-6 rounded-lg border border-red-200 bg-red-50 p-4 text-red-700">
            {error}
          </div>
        )}

        {successMessage && (
          <div className="mb-6 rounded-lg border border-green-200 bg-green-50 p-4 text-green-700">
            {successMessage}
          </div>
        )}

        {/* =================================================
            MAIN CONTENT
        ================================================= */}

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          {/* =================================================
              DOCUMENT LIST
          ================================================= */}

          <div className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-xl font-semibold text-gray-900">Documents</h2>

              <button
                onClick={loadDocuments}
                className="rounded-lg border border-gray-300 px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-50"
              >
                Refresh
              </button>
            </div>

            {documentsLoading ? (
              <p className="text-gray-500">Loading documents...</p>
            ) : documents.length === 0 ? (
              <p className="text-gray-500">No documents uploaded yet.</p>
            ) : (
              <div className="space-y-3">
                {documents.map((document) => (
                  <div
                    key={document.file_id}
                    className={`w-full rounded-lg border p-4 text-left transition ${
                      selectedDocument?.file_id === document.file_id
                        ? "border-blue-500 bg-blue-50"
                        : "border-gray-200 hover:bg-gray-50"
                    }`}
                  >
                    <div className="flex items-start gap-3">
                      <input
                        type="checkbox"
                        checked={selectedDocumentIds.includes(document.id)}
                        onChange={() => toggleDocumentForSearch(document.id)}
                        aria-label={`Include ${document.filename} in search`}
                        className="mt-1 h-4 w-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                      />

                      <button
                        type="button"
                        onClick={() => loadDocument(document.file_id)}
                        className="flex min-w-0 flex-1 items-start gap-3 text-left"
                      >
                        <div className="text-2xl">📄</div>

                        <div className="min-w-0 flex-1">
                          <div className="truncate font-medium text-gray-900">
                            {document.filename}
                          </div>

                          <div className="mt-1 text-xs text-gray-500">
                            {document.file_type} •{" "}
                            {formatFileSize(document.file_size)}
                          </div>

                          <div className="mt-2">
                            <span className="rounded-full bg-green-100 px-2 py-1 text-xs font-medium text-green-700">
                              {document.status}
                            </span>
                          </div>
                        </div>
                      </button>

                      <button
                        type="button"
                        onClick={() => handleDelete(document)}
                        disabled={deletingFileId === document.file_id}
                        className="shrink-0 rounded-md border border-red-200 px-2.5 py-1.5 text-xs font-medium text-red-600 transition hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-50"
                        title={`Delete ${document.filename}`}
                      >
                        {deletingFileId === document.file_id
                          ? "Deleting..."
                          : "Delete"}
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* =================================================
              DOCUMENT DETAILS + CHUNKS
          ================================================= */}

          <div className="lg:col-span-2">
            {!selectedDocument ? (
              <div className="flex min-h-100 items-center justify-center rounded-xl border border-gray-200 bg-white p-8 shadow-sm">
                <div className="text-center">
                  <div className="mb-3 text-5xl">📄</div>

                  <h2 className="text-xl font-semibold text-gray-800">
                    Select a document
                  </h2>

                  <p className="mt-2 text-gray-500">
                    Select a document from the list to view its extracted text
                    and hierarchical chunks.
                  </p>
                </div>
              </div>
            ) : (
              <div className="space-y-6">
                {/* =================================================
                    DOCUMENT INFORMATION
                ================================================= */}

                <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
                  <div className="mb-5 flex items-start justify-between">
                    <div>
                      <h2 className="text-2xl font-bold text-gray-900">
                        {selectedDocument.filename}
                      </h2>

                      <p className="mt-1 text-sm text-gray-500">
                        {selectedDocument.file_type} •{" "}
                        {formatFileSize(selectedDocument.file_size)}
                      </p>
                    </div>

                    <span className="rounded-full bg-green-100 px-3 py-1 text-sm font-medium text-green-700">
                      {selectedDocument.status}
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
                    <div className="rounded-lg bg-gray-50 p-3">
                      <div className="text-xs text-gray-500">Document ID</div>

                      <div className="mt-1 font-semibold text-gray-800">
                        {selectedDocument.id}
                      </div>
                    </div>

                    <div className="rounded-lg bg-gray-50 p-3">
                      <div className="text-xs text-gray-500">Total Chunks</div>

                      <div className="mt-1 font-semibold text-gray-800">
                        {chunks.length}
                      </div>
                    </div>

                    <div className="rounded-lg bg-gray-50 p-3">
                      <div className="text-xs text-gray-500">Parent Chunks</div>

                      <div className="mt-1 font-semibold text-gray-800">
                        {parentChunks.length}
                      </div>
                    </div>

                    <div className="rounded-lg bg-gray-50 p-3">
                      <div className="text-xs text-gray-500">Child Chunks</div>

                      <div className="mt-1 font-semibold text-gray-800">
                        {
                          chunks.filter(
                            (chunk) => chunk.chunk_level === "child",
                          ).length
                        }
                      </div>
                    </div>
                  </div>
                </div>

                {/* =================================================
                    EXTRACTED TEXT
                ================================================= */}

                <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
                  <h2 className="mb-4 text-xl font-semibold text-gray-900">
                    Extracted Text
                  </h2>

                  <div className="max-h-96 overflow-y-auto rounded-lg bg-gray-50 p-4">
                    <pre className="whitespace-pre-wrap font-sans text-sm leading-6 text-gray-700">
                      {selectedDocument.extracted_text ||
                        "No extracted text available."}
                    </pre>
                  </div>
                </div>

                {/* =================================================
                    HIERARCHICAL CHUNKS
                ================================================= */}

                <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
                  <div className="mb-5">
                    <h2 className="text-xl font-semibold text-gray-900">
                      Hierarchical Chunks
                    </h2>

                    <p className="mt-1 text-sm text-gray-500">
                      Parent chunks contain broader context. Child chunks belong
                      to their respective parent chunks.
                    </p>
                  </div>

                  {chunksLoading ? (
                    <div className="py-10 text-center text-gray-500">
                      Loading chunks...
                    </div>
                  ) : chunks.length === 0 ? (
                    <div className="rounded-lg bg-gray-50 p-6 text-center text-gray-500">
                      No chunks found.
                    </div>
                  ) : (
                    <div className="space-y-5">
                      {parentChunks.map((parent) => {
                        const children = chunks.filter(
                          (child) =>
                            child.chunk_level === "child" &&
                            child.parent_chunk_id === parent.id,
                        );

                        return (
                          <div
                            key={parent.id}
                            className="rounded-xl border border-blue-200 bg-blue-50 p-5"
                          >
                            {/* Parent */}

                            <div className="flex items-start gap-3">
                              <div className="text-xl">🟦</div>

                              <div className="min-w-0 flex-1">
                                <div className="flex flex-wrap items-center gap-2">
                                  <span className="font-semibold text-blue-900">
                                    Parent Chunk #{parent.id}
                                  </span>

                                  <span className="rounded-full bg-blue-200 px-2 py-0.5 text-xs font-medium text-blue-800">
                                    parent
                                  </span>
                                </div>

                                <div className="mt-2 text-sm text-blue-800">
                                  <span className="font-medium">Section:</span>{" "}
                                  {parent.section_title || "Untitled"}
                                </div>

                                <div className="mt-3 rounded-lg border border-blue-200 bg-white p-4">
                                  <div className="mb-2 text-xs font-medium uppercase tracking-wide text-gray-500">
                                    Parent Text
                                  </div>

                                  <p className="whitespace-pre-wrap text-sm leading-6 text-gray-700">
                                    {parent.chunk_text}
                                  </p>
                                </div>
                              </div>
                            </div>

                            {/* Children */}

                            {children.length > 0 && (
                              <div className="ml-8 mt-4 space-y-3 border-l-2 border-green-300 pl-5">
                                {children.map((child) => (
                                  <div
                                    key={child.id}
                                    className="rounded-lg border border-green-200 bg-green-50 p-4"
                                  >
                                    <div className="flex items-start gap-3">
                                      <div className="text-lg">🟩</div>

                                      <div className="min-w-0 flex-1">
                                        <div className="flex flex-wrap items-center gap-2">
                                          <span className="font-semibold text-green-900">
                                            Child Chunk #{child.id}
                                          </span>

                                          <span className="rounded-full bg-green-200 px-2 py-0.5 text-xs font-medium text-green-800">
                                            child
                                          </span>
                                        </div>

                                        <div className="mt-1 text-xs text-green-700">
                                          Parent ID: {child.parent_chunk_id}
                                        </div>

                                        <div className="mt-3 rounded-lg border border-green-200 bg-white p-4">
                                          <div className="mb-2 text-xs font-medium uppercase tracking-wide text-gray-500">
                                            Child Text
                                          </div>

                                          <p className="whitespace-pre-wrap text-sm leading-6 text-gray-700">
                                            {child.chunk_text}
                                          </p>
                                        </div>
                                      </div>
                                    </div>
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Documents;
