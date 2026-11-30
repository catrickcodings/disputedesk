"use server";
// Server Actions. These are public POST endpoints, so every input is validated here
// (never trust the browser). Access to the whole app is gated in src/proxy.ts.

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

import { ApiError, api } from "@/lib/api";
import { authEnabled, currentReviewer } from "@/lib/auth";

export type FormState = { error: string | null };

const CUSTOMER_ID = /^C\d{3}$/;

function message(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.status === 404) return "We couldn't find that customer.";
    if (err.status === 409) return "This case has already been decided.";
    if (err.status === 422) return "Please check the complaint and customer, then try again.";
    if (err.status === 429) return "Too many complaints in a short time. Please wait a minute and try again.";
    return err.message;
  }
  return "Something went wrong. Please try again.";
}

export async function triageAction(_prev: FormState, formData: FormData): Promise<FormState> {
  const customerId = String(formData.get("customer_id") ?? "").trim();
  const text = String(formData.get("text") ?? "").trim();

  if (!CUSTOMER_ID.test(customerId)) return { error: "Choose a customer (C001–C050)." };
  if (text.length < 10) return { error: "The complaint needs at least 10 characters." };
  if (text.length > 5000) return { error: "The complaint is too long (max 5,000 characters)." };

  let id: number;
  try {
    id = (await api.triage(customerId, text)).id;
  } catch (err) {
    return { error: message(err) };
  }
  revalidatePath("/cases");
  redirect(`/cases/${id}`); // throws: must stay outside the try/catch
}

export async function reviewAction(_prev: FormState, formData: FormData): Promise<FormState> {
  const id = Number(formData.get("case_id"));
  const intent = formData.get("intent");
  // With the login gate on, the reviewer IS the signed-in user; the form value is ignored,
  // so nobody can approve "as" someone else. Without the gate (local dev) we use the typed name.
  const signedIn = await currentReviewer();
  if (authEnabled() && !signedIn) return { error: "Your session has expired. Reload the page and sign in." };
  const reviewer = signedIn ?? String(formData.get("reviewer") ?? "").trim();
  const reason = String(formData.get("reason") ?? "").trim();
  const edited = String(formData.get("reply") ?? "").trim();
  const original = String(formData.get("original_reply") ?? "").trim();

  if (!Number.isInteger(id) || id <= 0) return { error: "Invalid case." };
  if (!reviewer || reviewer.length > 100) return { error: "Add your name so the audit trail records who decided." };

  try {
    if (intent === "approve") {
      await api.approve(id, reviewer, edited && edited !== original ? edited : undefined);
    } else if (intent === "reject") {
      if (!reason) return { error: "Add a reason to reject this case." };
      await api.reject(id, reviewer, reason.slice(0, 1000));
    } else {
      return { error: "Unknown action." };
    }
  } catch (err) {
    return { error: message(err) };
  }
  revalidatePath(`/cases/${id}`);
  revalidatePath("/cases");
  return { error: null };
}
