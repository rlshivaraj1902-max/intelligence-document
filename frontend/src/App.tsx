import { BrowserRouter, Routes, Route } from "react-router-dom";
import Home from "F:/intelligence document/frontend/src/pages/Home";
import Documents from "F:/intelligence document/frontend/src/pages/Documents";
import Navbar from "F:/intelligence document/frontend/src/components/navbar";
import Sidebar from "F:/intelligence document/frontend/src/components/sidebar";

function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-50">
        <Navbar />

        <div className="flex">
          <Sidebar />

          <main className="flex-1">
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/documents" element={<Documents />} />
            </Routes>
          </main>
        </div>
      </div>
    </BrowserRouter>
  );
}

export default App;
