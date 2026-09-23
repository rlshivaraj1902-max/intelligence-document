import api from "./api";

export const uploadDocument = async (file: File) => {
  const formData = new FormData();

  formData.append("file", file);

  const response = await api.post("/api/documents/upload", formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
  });

  return response.data;
};

export const getDocuments = async () => {
  const response = await api.get("/api/documents/");

  return response.data;
};

export const searchDocuments = async (
  query: string,
  topK = 5,
  documentIds?: number[],
  compare?: boolean,
) => {
  const response = await api.get("/api/documents/search", {
    params: {
      query,
      top_k: topK,
      document_ids: documentIds,
      compare,
    },
    paramsSerializer: {
      indexes: null,
    },
  });

  return response.data;
};

export const getDocument = async (fileId: string) => {
  const response = await api.get(`/api/documents/${fileId}`);

  return response.data;
};

export const getDocumentChunks = async (fileId: string) => {
  const response = await api.get(`/api/documents/${fileId}/chunks`);

  return response.data;
};

export const generateDocumentInsight = async (
  fileId: string,
  type: "summary" | "key_points" | "faq" | "step_by_step" | "timeline",
) => {
  const response = await api.post(`/api/documents/${fileId}/insights`, {
    type,
    top_k: 12,
  });

  return response.data;
};

export const deleteDocument = async (fileId: string) => {
  const response = await api.delete(`/api/documents/${fileId}`);

  return response.data;
};

export const deleteDocumentChunk = async (fileId: string, chunkId: number) => {
  const response = await api.delete(
    `/api/documents/${fileId}/chunks/${chunkId}`,
  );

  return response.data;
};
