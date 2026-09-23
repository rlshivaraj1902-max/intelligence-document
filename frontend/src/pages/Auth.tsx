import { useState } from "react";
import type { FormEvent } from "react";
import { useNavigate } from "react-router-dom";

import { requestOtp, verifyOtp } from "../services/authService";

function Auth() {
  const navigate = useNavigate();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [channel, setChannel] = useState<"email" | "mobile">("email");
  const [identifier, setIdentifier] = useState("");
  const [code, setCode] = useState("");
  const [otpRequested, setOtpRequested] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      const credentials = { identifier, purpose: mode } as const;
      if (!otpRequested) {
        const response = await requestOtp(credentials);
        setOtpRequested(true);
        if (response.development_otp) setCode(response.development_otp);
      } else {
        await verifyOtp(credentials, code);
        navigate("/documents");
      }
    } catch (requestError: any) {
      const detail = requestError.response?.data?.detail;
      setError(
        typeof detail === "string"
          ? detail
          : "The verification request could not be completed. Check that the backend is running and try again.",
      );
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
        <h1 className="mb-6 text-3xl font-semibold text-gray-900">{mode === "login" ? "Sign in with a code" : "Create your account"}</h1>
        <div className="mb-5 grid grid-cols-2 rounded-lg bg-gray-100 p-1">
          {(["email", "mobile"] as const).map((option) => (
            <button key={option} type="button" onClick={() => { setChannel(option); setIdentifier(""); }} className={`rounded-md px-3 py-2 text-sm font-medium ${channel === option ? "bg-white text-indigo-700 shadow-sm" : "text-gray-600"}`}>
              {option === "email" ? "Email address" : "Mobile number"}
            </button>
          ))}
        </div>
        <label className="mb-4 block text-sm font-medium text-gray-700">
          {channel === "email" ? "Email address" : "Mobile number"}
          <input value={identifier} onChange={(event) => setIdentifier(event.target.value)} type={channel === "email" ? "email" : "tel"} placeholder={channel === "mobile" ? "+14155552671" : "you@example.com"}
            required
            className="mt-2 w-full rounded-lg border border-gray-300 px-3 py-2"
          />
        </label>
        {otpRequested && <label className="mb-5 block text-sm font-medium text-gray-700">Verification code<input value={code} onChange={(event) => setCode(event.target.value)} inputMode="numeric" pattern="[0-9]{6}" maxLength={6} required className="mt-2 w-full rounded-lg border border-gray-300 px-3 py-2" /></label>}
        {error && <p className="mb-4 text-sm text-red-600">{error}</p>}
        <button
          disabled={loading}
          className="w-full rounded-lg bg-indigo-600 px-4 py-2.5 font-semibold text-white disabled:opacity-60"
        >
          {loading ? "Please wait..." : otpRequested ? "Verify code" : "Send verification code"}
        </button>
        <button
          type="button"
          onClick={() => { setMode(mode === "login" ? "register" : "login"); setOtpRequested(false); setCode(""); }}
          className="mt-4 w-full text-sm text-gray-600 underline"
        >
          {mode === "login"
            ? "Need an account? Register"
            : "Already have an account? Log in"}
        </button>
      </form>
    </main>
  );
}

export default Auth;
