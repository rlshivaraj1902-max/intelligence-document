function Documents() {
  return (
    <div className="p-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Documents</h1>

        <p className="mt-2 text-gray-600">Upload and manage your documents.</p>
      </div>

      {/* Upload Area */}
      <div className="rounded-xl border-2 border-dashed border-gray-300 bg-white p-12 text-center">
        <div className="mx-auto max-w-md">
          <div className="mb-4 text-5xl">📄</div>

          <h2 className="text-xl font-semibold text-gray-900">
            Upload your document
          </h2>

          <p className="mt-2 text-sm text-gray-500">
            PDF, DOCX, PPTX, TXT and more
          </p>

          <button className="mt-6 rounded-lg bg-black px-6 py-3 text-sm font-medium text-white hover:bg-gray-800">
            Choose File
          </button>
        </div>
      </div>

      {/* Documents */}
      <div className="mt-8">
        <h2 className="text-xl font-semibold text-gray-900">Your Documents</h2>

        <div className="mt-4 rounded-xl bg-white p-6 shadow-sm">
          <p className="text-gray-500">No documents uploaded yet.</p>
        </div>
      </div>
    </div>
  );
}

export default Documents;
