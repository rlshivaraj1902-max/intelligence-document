import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { useEffect, type ReactNode } from "react";
import Home from "./pages/home";
import Documents from "./pages/Documents";
import Chat from "./pages/Chat";
import Settings from "./pages/Settings";
import Navbar from "./components/navbar";
import Sidebar from "./components/sidebar";
import Auth from "./pages/Auth";
import {
  clearUserSession,
  fetchCurrentUserProfile,
  getToken,
  logout,
} from "./services/authService";

function ProtectedRoute({ children }: { children: ReactNode }) {
  return getToken() ? children : <Navigate to="/auth" replace />;
}

function App() {
  useEffect(() => {
    const syncUserSession = async () => {
      if (!getToken()) {
        clearUserSession();
        return;
      }

      try {
        await fetchCurrentUserProfile();
      } catch {
        logout();
        window.location.href = "/auth";
      }
    };

    syncUserSession();
  }, []);

  return (
    <BrowserRouter>
      <div className="app-shell min-h-screen">
        <Navbar />

        <div className="flex">
          <Sidebar />

          <main className="flex-1">
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/auth" element={<Auth />} />
              <Route
                path="/documents"
                element={
                  <ProtectedRoute>
                    <Documents />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/chat"
                element={
                  <ProtectedRoute>
                    <Chat />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/settings"
                element={
                  <ProtectedRoute>
                    <Settings />
                  </ProtectedRoute>
                }
              />
            </Routes>
          </main>
        </div>
      </div>
    </BrowserRouter>
  );
}

export default App;
