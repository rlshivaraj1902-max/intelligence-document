import api from "./api";

export interface ChatSource {
  citation?: number;
  document_id?: number;
  filename?: string | null;
  page_number?: number | null;
  section_title?: string | null;
  chunk_id?: number;
  similarity?: number;
}

export interface ChatResponse {
  question: string;
  answer: string;
  sources: ChatSource[];
  source_count: number;
}

export const askDocuments = async (
  question: string,
  topK = 5,
): Promise<ChatResponse> => {
  const response = await api.post<ChatResponse>("/api/chat/", {
    question,
    top_k: topK,
  });

  return response.data;
};