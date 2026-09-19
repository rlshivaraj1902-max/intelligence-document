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

export const getDocument = async (fileId: string) => {
  const response = await api.get(`/api/documents/${fileId}`);

  return response.data;
};

export const getDocumentChunks = async (fileId: string) => {
  const response = await api.get(`/api/documents/${fileId}/chunks`);

  return response.data;
};
