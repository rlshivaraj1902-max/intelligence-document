import { useState } from "react";
import { uploadDocument } from ".G:/intelligence document/frontend/src/services/documentservice";

function Documents() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState("");
  const [error, setError] = useState("");

  const handleFileChange = async (
    event: React.ChangeEvent<HTMLInputElement>,
  ) => {
    const file = event.target.files?.[0];

    if (!file) {
      return;
    }

    setSelectedFile(null);
    setUploadMessage("");
    setError("");

    const allowedTypes = [
      "application/pdf",
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
      "application/vnd.openxmlformats-officedocument.presentationml.presentation",
      "text/plain",
    ];

    if (!allowedTypes.includes(file.type)) {
      setError("Unsupported file type.");
      return;
    }

    setSelectedFile(file);
    setUploading(true);

    try {
      await uploadDocument(file);

      setUploadMessage("Document uploaded successfully.");
    } catch (error) {
      console.error(error);
      setError("Upload failed. Please check that the backend is running.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="mx-auto max-w-3xl">
        <h1 className="mb-2 text-3xl font-bold text-gray-900">Documents</h1>

        <p className="mb-8 text-gray-600">
          Upload documents for intelligent processing and search.
        </p>

        <div className="rounded-xl border border-gray-200 bg-white p-8 shadow-sm">
          <h2 className="mb-4 text-xl font-semibold">Upload Document</h2>

          <input
            type="file"
            accept=".pdf,.docx,.pptx,.txt"
            onChange={handleFileChange}
            disabled={uploading}
            className="mb-6 block w-full rounded-lg border border-gray-300 p-3"
          />

          {selectedFile && (
            <div className="mb-4 rounded-lg bg-gray-100 p-4">
              <p className="font-medium">Selected file:</p>

              <p className="text-gray-600">{selectedFile.name}</p>
            </div>
          )}

          {uploading && (
            <p className="mb-4 font-medium text-blue-600">
              Uploading document...
            </p>
          )}

          {uploadMessage && (
            <p className="mb-4 font-medium text-green-600">{uploadMessage}</p>
          )}

          {error && <p className="mb-4 font-medium text-red-600">{error}</p>}
        </div>
      </div>
    </div>
  );
}

export default Documents;
