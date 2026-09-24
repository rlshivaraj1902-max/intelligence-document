import { useState } from "react";
import type { FormEvent } from "react";
import { useNavigate } from "react-router-dom";

import { login, register } from "../services/authService";

function Auth() {
  const navigate = useNavigate();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (mode === "login") {
        await login({ email, password });
      } else {
        await register({ full_name: fullName, email, password });
        await login({ email, password, full_name: fullName });
      }
      navigate("/documents");
    } catch (requestError: any) {
      setError(requestError.response?.data?.detail ?? "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="flex min-h-[calc(100vh-4rem)] items-center justify-center px-6 py-12">
      <form
        onSubmit={submit}
        className="w-full max-w-md rounded-2xl border border-gray-200 bg-white p-8 shadow-sm"
      >
        <p className="mb-2 text-sm font-semibold uppercase tracking-[0.2em] text-indigo-600">
          Document intelligence
        </p>
        <h1 className="mb-6 text-3xl font-semibold text-gray-900">
          {mode === "login" ? "Sign in" : "Create your account"}
        </h1>

        {mode === "register" && (
          <label className="mb-4 block text-sm font-medium text-gray-700">
            Full name
            <input
              value={fullName}
              onChange={(event) => setFullName(event.target.value)}
              type="text"
              required
              className="mt-2 w-full rounded-lg border border-gray-300 px-3 py-2"
              placeholder="Jane Smith"
            />
          </label>
        )}

        <label className="mb-4 block text-sm font-medium text-gray-700">
          Email
          <input
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            type="email"
            required
            className="mt-2 w-full rounded-lg border border-gray-300 px-3 py-2"
          />
        </label>
        <label className="mb-5 block text-sm font-medium text-gray-700">
          Password
          <input
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            type="password"
            minLength={8}
            required
            className="mt-2 w-full rounded-lg border border-gray-300 px-3 py-2"
          />
        </label>
        {error && <p className="mb-4 text-sm text-red-600">{error}</p>}
        <button
          disabled={loading}
          className="w-full rounded-lg bg-indigo-600 px-4 py-2.5 font-semibold text-white disabled:opacity-60"
        >
          {loading
            ? "Please wait..."
            : mode === "login"
              ? "Sign in"
              : "Register"}
        </button>
        <button
          type="button"
          onClick={() => {
            setMode(mode === "login" ? "register" : "login");
            setError("");
          }}
          className="mt-4 w-full text-sm text-gray-600 underline"
        >
          {mode === "login"
            ? "Need an account? Register"
            : "Already have an account? Sign in"}
        </button>
      </form>
    </main>
  );
}

export default Auth;
