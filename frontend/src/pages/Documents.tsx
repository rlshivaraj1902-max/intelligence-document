import { useEffect, useState } from "react";

import {
  getDocument,
  getDocumentChunks,
  getDocuments,
  uploadDocument,
} from "../services/documentservice";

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

const Documents = () => {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);

  const [selectedDocument, setSelectedDocument] =
    useState<DocumentDetails | null>(null);

  const [chunks, setChunks] = useState<DocumentChunk[]>([]);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const [loading, setLoading] = useState(false);

  const [documentsLoading, setDocumentsLoading] = useState(true);

  const [chunksLoading, setChunksLoading] = useState(false);

  const [error, setError] = useState<string>("");

  const [successMessage, setSuccessMessage] = useState<string>("");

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
    } catch (err) {
      console.error(err);

      setError("Document upload failed. Please check the backend.");
    } finally {
      setLoading(false);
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
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="mx-auto max-w-7xl">
        {/* =================================================
            PAGE HEADER
        ================================================= */}

        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Documents</h1>

          <p className="mt-2 text-gray-600">
            Upload, inspect, and explore your processed documents.
          </p>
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
            UPLOAD SECTION
        ================================================= */}

        <div className="mb-8 rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <h2 className="mb-4 text-xl font-semibold text-gray-900">
            Upload Document
          </h2>

          <div className="flex flex-col gap-4 md:flex-row md:items-center">
            <input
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
          </div>

          {selectedFile && (
            <div className="mt-3 text-sm text-gray-600">
              Selected: <span className="font-medium">{selectedFile.name}</span>
            </div>
          )}
        </div>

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
                  <button
                    key={document.file_id}
                    onClick={() => loadDocument(document.file_id)}
                    className={`w-full rounded-lg border p-4 text-left transition ${
                      selectedDocument?.file_id === document.file_id
                        ? "border-blue-500 bg-blue-50"
                        : "border-gray-200 hover:bg-gray-50"
                    }`}
                  >
                    <div className="flex items-start gap-3">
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
                    </div>
                  </button>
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
