import { useEffect, useState } from "react";
import {
  getDocuments,
  uploadDocument,
} from "G:/intelligence document/frontend/src/services/documentservice";

interface DocumentItem {
  filename: string;
  file_type: string;
  file_size: number | null;
  status: string;
  created_at: string;
}

function Documents() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const [uploading, setUploading] = useState(false);
  const [loading, setLoading] = useState(true);

  const [uploadMessage, setUploadMessage] = useState("");
  const [error, setError] = useState("");

  const loadDocuments = async () => {
    try {
      setLoading(true);
      setError("");

      const data = await getDocuments();

      setDocuments(data.documents);
    } catch (err) {
      console.error(err);
      setError("Failed to load documents.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDocuments();
  }, []);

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

      await loadDocuments();
    } catch (err) {
      console.error(err);
      setError("Document upload failed.");
    } finally {
      setUploading(false);
    }
  };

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
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Documents</h1>

          <p className="mt-2 text-gray-600">
            Upload and manage your documents.
          </p>
        </div>

        {/* Upload section */}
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
              className="rounded-lg bg-black px-6 py-2 text-white disabled:cursor-not-allowed disabled:opacity-50"
            >
              {uploading ? "Uploading..." : "Upload"}
            </button>
          </div>

          {selectedFile && (
            <p className="mt-3 text-sm text-gray-600">
              Selected: {selectedFile.name}
            </p>
          )}

          {uploadMessage && (
            <p className="mt-3 text-sm text-green-600">{uploadMessage}</p>
          )}

          {error && <p className="mt-3 text-sm text-red-600">{error}</p>}
        </div>

        {/* Documents section */}
        <div className="rounded-xl bg-white p-6 shadow">
          <div className="mb-5 flex items-center justify-between">
            <h2 className="text-xl font-semibold">Your Documents</h2>

            <button
              onClick={loadDocuments}
              className="rounded-lg border border-gray-300 px-4 py-2 text-sm hover:bg-gray-50"
            >
              Refresh
            </button>
          </div>

          {loading ? (
            <p className="text-gray-500">Loading documents...</p>
          ) : documents.length === 0 ? (
            <p className="text-gray-500">No documents uploaded yet.</p>
          ) : (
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
                      key={document.filename}
                      className="border-b last:border-b-0"
                    >
                      <td className="px-4 py-4 font-medium text-gray-900">
                        {document.filename}
                      </td>

                      <td className="px-4 py-4 uppercase text-gray-600">
                        {document.file_type.replace(".", "")}
                      </td>

                      <td className="px-4 py-4 text-gray-600">
                        {formatFileSize(document.file_size)}
                      </td>

                      <td className="px-4 py-4">
                        <span className="rounded-full bg-green-100 px-3 py-1 text-xs font-medium text-green-700">
                          {document.status}
                        </span>
                      </td>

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
      </div>
    </div>
  );
}

export default Documents;
