type ApiOptions = RequestInit & { accessToken?: string };

export async function requestApi<T>(path: string, options: ApiOptions = {}): Promise<T> {
  const { accessToken, ...request } = options;
  const headers = new Headers(request.headers);
  headers.set("Accept", "application/json");
  if (request.body) headers.set("Content-Type", "application/json");
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);

  const response = await fetch(`/api${path}`, { ...request, headers });
  if (response.ok) return response.json() as Promise<T>;

  if (response.status === 401 || response.status === 403) {
    throw new Error("This view requires an authorized account.");
  }

  const body: { detail?: unknown } = await response.json().catch(() => ({}));
  if (typeof body.detail === "string" && response.status < 500) {
    throw new Error(body.detail);
  }
  throw new Error("The request failed. Please try again.");
}

export const formatAmount = new Intl.NumberFormat("en-KZ", {
  maximumFractionDigits: 2,
});
export const formatCount = new Intl.NumberFormat("en-KZ");
export const formatMoney = (amount: number) => `₸${formatAmount.format(amount)}`;
