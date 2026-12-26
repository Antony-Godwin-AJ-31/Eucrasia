import { apiClient } from "./client";

export const getCases = async (filters?: { status?: string; urgency?: string }) => {
  const { data } = await apiClient.get("/cases", { params: filters });
  return data;
};

export const getCase = async (id: string) => {
  const { data } = await apiClient.get(`/cases/${id}`);
  return data;
};

export const claimCase = async (id: string) => {
  const { data } = await apiClient.post(`/cases/${id}/claim`);
  return data;
};

export const updateCaseStatus = async (id: string, case_status: string) => {
  const { data } = await apiClient.patch(`/cases/${id}/status`, { case_status });
  return data;
};

export const createNote = async (id: string, noteData: { note_text: string; is_private: boolean }) => {
  const { data } = await apiClient.post(`/cases/${id}/notes`, noteData);
  return data;
};

export const getNotes = async (id: string) => {
  const { data } = await apiClient.get(`/cases/${id}/notes`);
  return data;
};

export const downloadReport = async (caseId: string, reportId: string) => {
  const response = await apiClient.get(`/cases/${caseId}/reports/${reportId}/download`, {
    responseType: "blob",
  });

  const url = window.URL.createObjectURL(new Blob([response.data]));
  const link = document.createElement("a");
  link.href = url;

  const contentDisposition = response.headers["content-disposition"];
  let fileName = "report.pdf";
  if (contentDisposition) {
    const fileNameMatch = contentDisposition.match(/filename="?([^"]+)"?/);
    if (fileNameMatch && fileNameMatch.length === 2) {
      fileName = fileNameMatch[1];
    }
  }

  link.setAttribute("download", fileName);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);

  return true;
};