"use client";

import { useState } from "react";
import { useParams, useSearchParams } from "next/navigation";
import { acknowledgeEventAsContact } from "@/lib/api/rhm";

export default function ContactAlertAcknowledgementPage() {
  const params = useParams<{ eventId: string }>();
  const searchParams = useSearchParams();
  const token = searchParams?.get("token");
  const [message, setMessage] = useState("Review the alert, then confirm that you have seen it.");
  const [failed, setFailed] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const acknowledge = async () => {
    if (!token || !params?.eventId) {
      setFailed(true);
      setMessage("This acknowledgement link is incomplete.");
      return;
    }
    setSubmitting(true);
    try {
      await acknowledgeEventAsContact(params.eventId, token);
      setMessage("Thank you. The caregiver team has been notified that you acknowledged this alert.");
    } catch {
      setFailed(true);
      setMessage("This alert could not be acknowledged. The link may have expired or already been used.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="min-h-[60vh] flex items-center justify-center p-6">
      <div className={`max-w-lg rounded-2xl border p-8 text-center shadow-sm ${failed ? "border-red-200 bg-red-50 text-red-800" : "border-slate-200 bg-white text-slate-800"}`}>
        <h1 className="text-2xl font-bold mb-3">Health alert response</h1>
        <p>{message}</p>
        {token && !failed && !message.startsWith("Thank you") && (
          <button type="button" onClick={acknowledge} disabled={submitting} className="mt-6 px-5 py-3 rounded-lg bg-blue-700 text-white font-semibold disabled:opacity-50">
            {submitting ? "Sending…" : "I have seen this alert"}
          </button>
        )}
      </div>
    </main>
  );
}
