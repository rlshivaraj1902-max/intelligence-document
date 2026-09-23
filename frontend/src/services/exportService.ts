import api from "./api";

export type ExportFormat = "pdf" | "docx" | "txt" | "md";

export const downloadExport = async (
  title: string,
  content: string,
  format: ExportFormat,
) => {
  const response = await api.post(
    "/api/export",
    { title, content, format },
    {
      responseType: "blob",
    },
  );
  const url = URL.createObjectURL(response.data);
  const link = document.createElement("a");
  link.href = url;
  link.download = `${title.replace(/[^a-z0-9._-]+/gi, "-") || "export"}.${format}`;
  link.click();
  URL.revokeObjectURL(url);
};
