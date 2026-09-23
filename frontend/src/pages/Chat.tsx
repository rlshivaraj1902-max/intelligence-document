import { useEffect, useRef, useState } from "react";

import {
  askDocuments,
  translateForSpeech,
  type ChatResponse,
  type ChatSource,
} from "../services/chatService";
import { downloadExport, type ExportFormat } from "../services/exportService";

interface ConversationMessage {
  id: number;
  question: string;
  response?: ChatResponse;
  error?: string;
}

interface SpeechRecognitionResultEvent extends Event {
  results: SpeechRecognitionResultList;
}

type SpeechLanguage = "en-US" | "kn-IN";

interface SpeechRecognitionErrorEvent extends Event {
  error?: string;
}

interface SpeechRecognitionInstance extends EventTarget {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  onend: (() => void) | null;
  onerror: ((event: Event) => void) | null;
  onresult: ((event: SpeechRecognitionResultEvent) => void) | null;
  start: () => void;
  stop: () => void;
}

interface SpeechRecognitionConstructor {
  new (): SpeechRecognitionInstance;
}

interface SpeechWindow extends Window {
  SpeechRecognition?: SpeechRecognitionConstructor;
  webkitSpeechRecognition?: SpeechRecognitionConstructor;
}

const formatSourceLocation = (source: ChatSource) => {
  const details = [
    source.filename || "Document",
    source.page_number ? `Page ${source.page_number}` : null,
    source.section_title || null,
  ].filter(Boolean);

  return details.join(" · ");
};

function Chat() {
  const [question, setQuestion] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ConversationMessage[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [exportFormat, setExportFormat] = useState<ExportFormat>("pdf");
  const [isListening, setIsListening] = useState(false);
  const [outputLanguage, setOutputLanguage] = useState<SpeechLanguage>("en-US");
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [selectedVoiceName, setSelectedVoiceName] = useState("");
  const selectedVoiceManuallyRef = useRef(false);
  const [isSpeechPaused, setIsSpeechPaused] = useState(false);
  const [speakingMessageId, setSpeakingMessageId] = useState<number | null>(
    null,
  );
  const [voiceSupported] = useState(() => {
    const speechWindow = window as SpeechWindow;
    return Boolean(
      speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition,
    );
  });
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const voiceQueryRef = useRef(false);
  const speechRunRef = useRef(0);

  useEffect(() => {
    const loadVoices = () =>
      setVoices(window.speechSynthesis?.getVoices() || []);
    loadVoices();
    window.speechSynthesis?.addEventListener("voiceschanged", loadVoices);
    return () => {
      recognitionRef.current?.stop();
      window.speechSynthesis?.cancel();
      window.speechSynthesis?.removeEventListener("voiceschanged", loadVoices);
    };
  }, []);

  useEffect(() => {
    if (selectedVoiceManuallyRef.current || voices.length === 0) return;

    const preferredLanguage = outputLanguage.toLowerCase();
    const preferredVoice = voices.find((voice) =>
      voice.lang.toLowerCase().startsWith(preferredLanguage.slice(0, 2)),
    );

    if (preferredVoice) {
      setSelectedVoiceName(preferredVoice.name);
    }
  }, [outputLanguage, voices]);

  const stopSpeaking = () => {
    speechRunRef.current += 1;
    window.speechSynthesis?.cancel();
    setSpeakingMessageId(null);
    setIsSpeechPaused(false);
  };

  const speakAnswer = async (messageId: number, answer: string) => {
    if (!window.speechSynthesis) {
      setError("Voice output is not supported in this browser.");
      return;
    }

    if (speakingMessageId === messageId) {
      stopSpeaking();
      return;
    }

    stopSpeaking();
    const speechRun = ++speechRunRef.current;
    let speechText = answer;
    if (outputLanguage === "kn-IN") {
      try {
        speechText = await translateForSpeech(answer, outputLanguage);
      } catch {
        setError("We could not translate this answer to Kannada for speech.");
        return;
      }
    }

    if (speechRun !== speechRunRef.current) return;
    const chunks = speechText.match(/[^.!?\n]+[.!?]?(?:\s+|$)/g) || [
      speechText,
    ];
    const selectedVoice = voices.find(
      (voice) => voice.name === selectedVoiceName,
    );
    const speakChunk = (index: number) => {
      if (speechRun !== speechRunRef.current || index >= chunks.length) {
        setSpeakingMessageId(null);
        setIsSpeechPaused(false);
        return;
      }
      const utterance = new SpeechSynthesisUtterance(chunks[index].trim());
      utterance.lang = outputLanguage;
      if (selectedVoice) utterance.voice = selectedVoice;
      utterance.onend = () => speakChunk(index + 1);
      utterance.onerror = () => {
        setSpeakingMessageId(null);
        setIsSpeechPaused(false);
        setError("Voice output failed. Please try again.");
      };
      window.speechSynthesis.speak(utterance);
    };
    setSpeakingMessageId(messageId);
    setIsSpeechPaused(false);
    speakChunk(0);
  };

  const toggleSpeechPause = () => {
    if (!window.speechSynthesis || speakingMessageId === null) return;
    if (isSpeechPaused) {
      window.speechSynthesis.resume();
      setIsSpeechPaused(false);
    } else {
      window.speechSynthesis.pause();
      setIsSpeechPaused(true);
    }
  };

  const toggleVoiceInput = () => {
    const speechWindow = window as SpeechWindow;
    const Recognition =
      speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition;

    if (!Recognition) {
      setError("Voice input is not supported in this browser.");
      return;
    }

    if (isListening) {
      recognitionRef.current?.stop();
      return;
    }

    const recognition = new Recognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = "en-US";
    recognition.onresult = (event) => {
      const transcript = Array.from(event.results)
        .map((result) => result[0]?.transcript || "")
        .join(" ")
        .trim();

      if (transcript) {
        voiceQueryRef.current = true;
        setQuestion(transcript);
        setError("");
      }
    };
    recognition.onerror = (event) => {
      setIsListening(false);
      const recognitionError = (event as SpeechRecognitionErrorEvent).error;
      setError(
        recognitionError === "not-allowed" ||
          recognitionError === "service-not-allowed"
          ? "Microphone permission was denied. Allow microphone access and try again."
          : "We could not hear that. Please try the microphone again.",
      );
    };
    recognition.onend = () => {
      recognitionRef.current = null;
      setIsListening(false);
    };

    recognitionRef.current = recognition;
    setError("");
    setIsListening(true);
    recognition.start();
  };

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    const trimmedQuestion = question.trim();

    if (!trimmedQuestion || loading) {
      return;
    }

    const messageId = Date.now();
    const shouldSpeakResponse = voiceQueryRef.current;
    voiceQueryRef.current = false;
    setQuestion("");
    setError("");
    setLoading(true);
    setMessages((current) => [
      ...current,
      { id: messageId, question: trimmedQuestion },
    ]);

    try {
      const response = await askDocuments(trimmedQuestion, 5, conversationId);

      setConversationId(response.conversation_id);

      setMessages((current) =>
        current.map((message) =>
          message.id === messageId ? { ...message, response } : message,
        ),
      );

      if (shouldSpeakResponse) {
        speakAnswer(messageId, response.answer);
      }
    } catch (requestError) {
      console.error("Chat request failed:", requestError);
      const responseDetail = (
        requestError as {
          response?: { data?: { detail?: string } };
        }
      ).response?.data?.detail;
      const message = responseDetail
        ? `We could not answer that question: ${responseDetail}`
        : "We could not answer that question. Check that the backend is running and try again.";

      setError(message);
      setMessages((current) =>
        current.map((item) =>
          item.id === messageId ? { ...item, error: message } : item,
        ),
      );
    } finally {
      setLoading(false);
    }
  };

  const startNewConversation = () => {
    setConversationId(null);
    setMessages([]);
    setQuestion("");
    setError("");
  };

  return (
    <div className="chat-page min-h-[calc(100vh-4rem)] px-4 py-8 sm:px-8">
      <div className="mx-auto max-w-4xl">
        <header className="mb-8">
          <div className="flex items-start justify-between gap-4">
            <div>
              <p className="text-sm font-semibold uppercase tracking-[0.18em] text-indigo-600">
                Ask Documents
              </p>
              <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-950">
                A clearer way to find the answer.
              </h1>
            </div>
            <button
              type="button"
              onClick={startNewConversation}
              disabled={loading || messages.length === 0}
              className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
            >
              New conversation
            </button>
          </div>
          <p className="mt-2 max-w-2xl text-slate-600">
            Ask a question about your uploaded documents and review the sources
            behind every response.
          </p>
        </header>

        <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          <div className="min-h-90 space-y-6 p-5 sm:p-8">
            {messages.length === 0 ? (
              <div className="flex min-h-75 flex-col items-center justify-center text-center">
                <div className="chat-empty-icon flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-50 text-2xl text-indigo-600">
                  ✦
                </div>
                <h2 className="mt-5 text-lg font-semibold text-slate-900">
                  What would you like to know?
                </h2>
                <p className="mt-2 max-w-md text-sm leading-6 text-slate-500">
                  Your question will be matched against the content of your
                  uploaded documents.
                </p>
              </div>
            ) : (
              messages.map((message) => (
                <article key={message.id} className="space-y-4">
                  <div className="ml-auto max-w-3xl rounded-2xl rounded-br-md bg-slate-900 px-5 py-4 text-white">
                    <p className="text-sm leading-6">{message.question}</p>
                  </div>

                  {message.response && (
                    <div className="max-w-3xl rounded-2xl rounded-bl-md border border-slate-200 bg-slate-50 px-5 py-4">
                      <p className="whitespace-pre-wrap text-sm leading-7 text-slate-700">
                        {message.response.answer}
                      </p>

                      <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-slate-200 pt-4">
                        <button
                          type="button"
                          onClick={() =>
                            speakAnswer(message.id, message.response!.answer)
                          }
                          className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100"
                        >
                          {speakingMessageId === message.id
                            ? "Stop speaking"
                            : "Read aloud"}
                        </button>
                        {speakingMessageId === message.id && (
                          <button
                            type="button"
                            onClick={toggleSpeechPause}
                            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100"
                          >
                            {isSpeechPaused ? "Resume" : "Pause"}
                          </button>
                        )}
                        <select
                          value={outputLanguage}
                          onChange={(event) =>
                            setOutputLanguage(
                              event.target.value as SpeechLanguage,
                            )
                          }
                          className="rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-700"
                          aria-label="Speech output language"
                        >
                          <option value="en-US">English speech</option>
                          <option value="kn-IN">Kannada speech</option>
                        </select>
                        <select
                          value={selectedVoiceName}
                          onChange={(event) => {
                            selectedVoiceManuallyRef.current = Boolean(
                              event.target.value,
                            );
                            setSelectedVoiceName(event.target.value);
                          }}
                          className="max-w-52 rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-700"
                          aria-label="Speech voice"
                        >
                          <option value="">Default voice</option>
                          {voices.map((voice) => (
                            <option
                              key={`${voice.name}-${voice.lang}`}
                              value={voice.name}
                            >
                              {voice.name} ({voice.lang})
                            </option>
                          ))}
                        </select>
                        <select
                          value={exportFormat}
                          onChange={(event) =>
                            setExportFormat(event.target.value as ExportFormat)
                          }
                          className="rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-700"
                          aria-label="Export format"
                        >
                          <option value="pdf">PDF</option>
                          <option value="docx">DOCX</option>
                          <option value="txt">TXT</option>
                          <option value="md">Markdown</option>
                        </select>
                        <button
                          type="button"
                          onClick={() =>
                            downloadExport(
                              message.question,
                              message.response!.answer,
                              exportFormat,
                            )
                          }
                          className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100"
                        >
                          Export answer
                        </button>
                      </div>

                      {message.response.sources.length > 0 && (
                        <div className="mt-5 border-t border-slate-200 pt-4">
                          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                            Sources ({message.response.source_count})
                          </p>
                          <div className="mt-3 grid gap-2">
                            {message.response.sources.map((source, index) => (
                              <div
                                key={`${source.chunk_id ?? index}-${source.source_number ?? index}`}
                                className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-600"
                              >
                                <span className="font-semibold text-indigo-600">
                                  [{source.source_number ?? index + 1}]
                                </span>{" "}
                                {formatSourceLocation(source)}
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  {message.error && (
                    <p className="max-w-3xl rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">
                      {message.error}
                    </p>
                  )}
                </article>
              ))
            )}

            {loading && (
              <div className="flex items-center gap-3 text-sm text-slate-500">
                <span className="h-2 w-2 animate-pulse rounded-full bg-indigo-500" />
                Searching your documents and preparing an answer...
              </div>
            )}
          </div>

          <div className="border-t border-slate-200 bg-slate-50 p-4 sm:p-5">
            <form
              onSubmit={handleSubmit}
              className="flex flex-col gap-3 sm:flex-row"
            >
              <label htmlFor="document-question" className="sr-only">
                Ask a question about your documents
              </label>
              <input
                id="document-question"
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="Ask a question about your documents..."
                maxLength={2000}
                disabled={loading}
                className="min-w-0 flex-1 rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100 disabled:cursor-not-allowed disabled:bg-slate-100"
              />
              <button
                type="button"
                onClick={toggleVoiceInput}
                disabled={loading || !voiceSupported}
                title={
                  voiceSupported
                    ? "Use voice input"
                    : "Voice input is not supported in this browser"
                }
                className={`rounded-xl border px-4 py-3 text-sm font-semibold transition disabled:cursor-not-allowed disabled:opacity-50 ${
                  isListening
                    ? "border-red-300 bg-red-50 text-red-700 hover:bg-red-100"
                    : "border-slate-300 bg-white text-slate-700 hover:bg-slate-100"
                }`}
              >
                {isListening ? "Stop listening" : "Voice input"}
              </button>
              <button
                type="submit"
                disabled={loading || !question.trim()}
                className="rounded-xl bg-indigo-600 px-6 py-3 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
              >
                {loading ? "Asking..." : "Ask"}
              </button>
            </form>
            <p className="mt-2 text-xs text-slate-500">
              {isListening
                ? "Listening... ask your question, then submit the transcript."
                : voiceSupported
                  ? "Use voice input to dictate a question, or read any answer aloud."
                  : "Voice input is unavailable in this browser; text chat remains available."}
            </p>
            {error && <p className="mt-3 text-xs text-red-600">{error}</p>}
          </div>
        </section>
      </div>
    </div>
  );
}

export default Chat;
