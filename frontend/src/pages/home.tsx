function Home() {
  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <h1 className="text-3xl font-bold text-gray-900">
        Document Intelligence
      </h1>

      <p className="mt-2 text-gray-600">
        Upload, search, understand, and chat with your documents.
      </p>

      <div className="mt-8 grid gap-6 md:grid-cols-3">
        <div className="rounded-xl bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold">Documents</h2>
          <p className="mt-2 text-sm text-gray-500">
            Upload and manage your documents.
          </p>
        </div>

        <div className="rounded-xl bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold">AI Chat</h2>
          <p className="mt-2 text-sm text-gray-500">
            Ask questions about your documents.
          </p>
        </div>

        <div className="rounded-xl bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold">Search</h2>
          <p className="mt-2 text-sm text-gray-500">
            Find information using semantic search.
          </p>
        </div>
      </div>
    </div>
  );
}

export default Home;
