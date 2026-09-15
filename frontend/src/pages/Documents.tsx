import { useEffect, useState } from "react";

import {
  getDocuments,
  getDocument,
  uploadDocument,
} from "../services/documentService";

type DocumentItem = {
  id: number;
  file_id: string;
  filename: string;
  saved_filename: string;
  file_type: string;
  file_size: number | null;
  status: string;
  created_at: string;
  updated_at: string;
};

function Documents() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const [selectedDocument, setSelectedDocument] = useState<DocumentItem | null>(
    null,
  );

  const [documentText, setDocumentText] = useState("");

  const [uploading, setUploading] = useState(false);

  const [loading, setLoading] = useState(true);

  const [loadingDocument, setLoadingDocument] = useState(false);

  const [uploadMessage, setUploadMessage] = useState("");

  const [error, setError] = useState("");

  /*
   * Load all documents
   */
  const loadDocuments = async () => {
    try {
      setLoading(true);
      setError("");

      const data = await getDocuments();

      setDocuments(data.documents || []);
    } catch (err) {
      console.error(err);

      setError(
        "Failed to load documents. Please check that the backend is running.",
      );
    } finally {
      setLoading(false);
    }
  };

  /*
   * Load documents when page opens
   */
  useEffect(() => {
    loadDocuments();
  }, []);

  /*
   * Handle file selection
   */
  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];

    if (!file) {
      return;
    }

    const allowedTypes = [".pdf", ".docx", ".pptx", ".txt"];

    const extension = "." + file.name.split(".").pop()?.toLowerCase();

    if (!allowedTypes.includes(extension)) {
      setError("Unsupported file type. Please select PDF, DOCX, PPTX, or TXT.");

      setSelectedFile(null);

      return;
    }

    setError("");
    setUploadMessage("");

    setSelectedFile(file);
  };

  /*
   * Upload document
   */
  const handleUpload = async () => {
    if (!selectedFile) {
      setError("Please select a file first.");

      return;
    }

    try {
      setUploading(true);

      setError("");
      setUploadMessage("");

      await uploadDocument(selectedFile);

      setUploadMessage("Document uploaded and processed successfully.");

      setSelectedFile(null);

      /*
       * Refresh document list
       */
      await loadDocuments();
    } catch (err) {
      console.error(err);

      setError("Document upload failed. Please check the backend.");
    } finally {
      setUploading(false);
    }
  };

  /*
   * Open document
   */
  const handleDocumentClick = async (document: DocumentItem) => {
    try {
      setLoadingDocument(true);

      setError("");

      const data = await getDocument(document.file_id);

      setSelectedDocument(document);

      setDocumentText(data.extracted_text || "");
    } catch (err) {
      console.error(err);

      setError("Failed to load document.");
    } finally {
      setLoadingDocument(false);
    }
  };

  /*
   * Close document viewer
   */
  const handleCloseDocument = () => {
    setSelectedDocument(null);

    setDocumentText("");
  };

  /*
   * Format file size
   */
  const formatFileSize = (size: number | null) => {
    if (size === null) {
      return "-";
    }

    if (size < 1024) {
      return `${size} B`;
    }

    if (size < 1024 * 1024) {
      return `${(size / 1024).toFixed(1)} KB`;
    }

    return `${(size / (1024 * 1024)).toFixed(1)} MB`;
  };

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="mx-auto max-w-6xl">
        {/* PAGE HEADER */}

        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Documents</h1>

          <p className="mt-2 text-gray-600">
            Upload and manage your documents.
          </p>
        </div>

        {/* UPLOAD SECTION */}

        <div className="mb-8 rounded-xl bg-white p-6 shadow">
          <h2 className="mb-4 text-xl font-semibold">Upload Document</h2>

          <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
            <input
              type="file"
              accept=".pdf,.docx,.pptx,.txt"
              onChange={handleFileChange}
              className="block w-full rounded-lg border border-gray-300 p-2"
            />

            <button
              onClick={handleUpload}
              disabled={uploading || !selectedFile}
              className="rounded-lg bg-black px-6 py-2 text-white transition hover:bg-gray-800 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {uploading ? "Uploading..." : "Upload"}
            </button>
          </div>

          {/* SELECTED FILE */}

          {selectedFile && (
            <p className="mt-3 text-sm text-gray-600">
              Selected: {selectedFile.name}
            </p>
          )}

          {/* SUCCESS MESSAGE */}

          {uploadMessage && (
            <p className="mt-3 text-sm text-green-600">{uploadMessage}</p>
          )}

          {/* ERROR MESSAGE */}

          {error && <p className="mt-3 text-sm text-red-600">{error}</p>}
        </div>

        {/* DOCUMENT LIST */}

        <div className="rounded-xl bg-white p-6 shadow">
          <div className="mb-5 flex items-center justify-between">
            <div>
              <h2 className="text-xl font-semibold">Your Documents</h2>

              <p className="mt-1 text-sm text-gray-500">
                {documents.length} document
                {documents.length !== 1 ? "s" : ""}
              </p>
            </div>

            <button
              onClick={loadDocuments}
              disabled={loading}
              className="rounded-lg border border-gray-300 px-4 py-2 text-sm transition hover:bg-gray-50 disabled:opacity-50"
            >
              {loading ? "Loading..." : "Refresh"}
            </button>
          </div>

          {/* LOADING */}

          {loading ? (
            <div className="py-10 text-center">
              <p className="text-gray-500">Loading documents...</p>
            </div>
          ) : documents.length === 0 ? (
            /* EMPTY STATE */

            <div className="py-10 text-center">
              <p className="text-gray-500">No documents uploaded yet.</p>

              <p className="mt-2 text-sm text-gray-400">
                Upload a PDF, DOCX, PPTX, or TXT file to get started.
              </p>
            </div>
          ) : (
            /* DOCUMENT TABLE */

            <div className="overflow-x-auto">
              <table className="w-full border-collapse">
                <thead>
                  <tr className="border-b text-left text-sm text-gray-500">
                    <th className="px-4 py-3">Document</th>

                    <th className="px-4 py-3">Type</th>

                    <th className="px-4 py-3">Size</th>

                    <th className="px-4 py-3">Status</th>

                    <th className="px-4 py-3">Uploaded</th>
                  </tr>
                </thead>

                <tbody>
                  {documents.map((document) => (
                    <tr
                      key={document.file_id}
                      className="border-b last:border-b-0 hover:bg-gray-50"
                    >
                      {/* DOCUMENT NAME */}

                      <td className="px-4 py-4">
                        <button
                          onClick={() => handleDocumentClick(document)}
                          className="text-left font-medium text-gray-900 hover:underline"
                        >
                          {document.filename}
                        </button>
                      </td>

                      {/* TYPE */}

                      <td className="px-4 py-4 uppercase text-gray-600">
                        {document.file_type.replace(".", "")}
                      </td>

                      {/* SIZE */}

                      <td className="px-4 py-4 text-gray-600">
                        {formatFileSize(document.file_size)}
                      </td>

                      {/* STATUS */}

                      <td className="px-4 py-4">
                        <span className="rounded-full bg-green-100 px-3 py-1 text-xs font-medium text-green-700">
                          {document.status}
                        </span>
                      </td>

                      {/* DATE */}

                      <td className="px-4 py-4 text-sm text-gray-500">
                        {new Date(document.created_at).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* DOCUMENT VIEWER */}

        {selectedDocument && (
          <div className="mt-8 rounded-xl bg-white p-6 shadow">
            {/* VIEWER HEADER */}

            <div className="mb-6 flex items-center justify-between">
              <div>
                <h2 className="text-xl font-semibold text-gray-900">
                  {selectedDocument.filename}
                </h2>

                <p className="mt-1 text-sm text-gray-500">
                  {selectedDocument.file_type.toUpperCase()}

                  {" · "}

                  {formatFileSize(selectedDocument.file_size)}
                </p>
              </div>

              <button
                onClick={handleCloseDocument}
                className="rounded-lg border border-gray-300 px-4 py-2 text-sm transition hover:bg-gray-50"
              >
                Close
              </button>
            </div>

            {/* DOCUMENT CONTENT */}

            {loadingDocument ? (
              <div className="py-10 text-center">
                <p className="text-gray-500">Loading document...</p>
              </div>
            ) : (
              <div className="max-h-[600px] overflow-y-auto rounded-lg bg-gray-50 p-6">
                <pre className="whitespace-pre-wrap font-sans text-sm leading-7 text-gray-800">
                  {documentText || "No extracted text available."}
                </pre>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default Documents;
