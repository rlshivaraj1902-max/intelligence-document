import api from "./api";

export interface ChatSource {
  source_number?: number;
  document_id?: number;
  filename?: string | null;
  page_number?: number | null;
  section_title?: string | null;
  chunk_id?: number;
  similarity?: number;
  reranker_score?: number;
}

export interface ChatResponse {
  conversation_id: string;
  question: string;
  answer: string;
  sources: ChatSource[];
  source_count: number;
}

export const askDocuments = async (
  question: string,
  topK = 5,
  conversationId: string | null = null,
): Promise<ChatResponse> => {
  const response = await api.post<ChatResponse>("/api/chat/", {
    question,
    top_k: topK,
    conversation_id: conversationId,
  });

  return response.data;
};
