export async function apiFetch(input: string, init?: RequestInit) {
  const response = await fetch(input, init);
  if (response.status === 401 && input.startsWith("/api/backend/") && typeof window !== "undefined") window.location.replace("/auth/signin");
  return response;
}