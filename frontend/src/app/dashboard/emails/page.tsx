// frontend/src/app/dashboard/emails/page.tsx
"use client";

import { useEffect, useState } from "react";
import { fetchEmails } from "@/lib/api";

type EmailRecord = {
  email_id: string;
  from_address: string;
  subject: string;
  body: string;
  category?: string;
  status: string;
  auto_reply?: string;
  created_at?: string;
  updated_at?: string;
};

export default function EmailsPage() {
  const [emails, setEmails] = useState<EmailRecord[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const data = await fetchEmails();
        setEmails(data);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading) {
    return <div className="text-sm text-slate-500">Loading emails...</div>;
  }

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold text-slate-800">Emails</h1>
      <div className="overflow-auto rounded-xl border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full text-sm">
          <thead className="bg-slate-50 text-slate-600">
            <tr>
              <th className="px-4 py-2 text-left font-medium">Email ID</th>
              <th className="px-4 py-2 text-left font-medium">From</th>
              <th className="px-4 py-2 text-left font-medium">Subject</th>
              <th className="px-4 py-2 text-left font-medium">Category</th>
              <th className="px-4 py-2 text-left font-medium">Status</th>
            </tr>
          </thead>
          <tbody>
            {emails.map((email) => (
              <tr
                key={email.email_id}
                className="border-t border-slate-100 align-top hover:bg-slate-50"
              >
                <td className="px-4 py-2">{email.email_id}</td>
                <td className="px-4 py-2">{email.from_address}</td>
                <td className="px-4 py-2 w-64">
                  <div className="font-medium text-slate-800">
                    {email.subject}
                  </div>
                  <div className="text-xs text-slate-500 line-clamp-2">
                    {email.body}
                  </div>
                </td>
                <td className="px-4 py-2">
                  <span className="inline-flex rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-700">
                    {email.category || "Uncategorized"}
                  </span>
                </td>
                <td className="px-4 py-2">
                  <span
                    className={`inline-flex rounded-full px-2 py-0.5 text-xs ${
                      email.status === "processed"
                        ? "bg-emerald-50 text-emerald-700"
                        : "bg-slate-100 text-slate-700"
                    }`}
                  >
                    {email.status}
                  </span>
                </td>
              </tr>
            ))}
            {emails.length === 0 && (
              <tr>
                <td
                  colSpan={5}
                  className="px-4 py-6 text-center text-slate-500"
                >
                  No emails found.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}