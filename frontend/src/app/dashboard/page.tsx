// frontend/src/app/dashboard/page.tsx
"use client";

import { useEffect, useState } from "react";
import { fetchDashboardSummary, triggerEmailProcessing } from "@/lib/api";

type Summary = {
  total_inventory_items: number;
  total_stock: number;
  low_stock_items: number;
  total_emails: number;
  processed_emails: number;
  order_emails: number;
  inquiry_emails: number;
};

export default function DashboardOverviewPage() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState(false);

  async function loadSummary() {
    setLoading(true);
    try {
      const data = await fetchDashboardSummary();
      setSummary(data);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadSummary();
  }, []);

  async function handleProcessEmails() {
    setProcessing(true);
    try {
      await triggerEmailProcessing();
      // Optionally wait then refresh:
      setTimeout(loadSummary, 2000);
    } finally {
      setProcessing(false);
    }
  }

  if (loading || !summary) {
    return (
      <div className="text-sm text-slate-500">Loading dashboard...</div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h1 className="text-xl font-semibold text-slate-800">Overview</h1>
        <button
          onClick={handleProcessEmails}
          disabled={processing}
          className="rounded-lg bg-indigo-600 text-white px-4 py-2 text-sm hover:bg-indigo-700 disabled:opacity-60"
        >
          {processing ? "Processing emails..." : "Sync & Process Emails"}
        </button>
      </div>

      <section className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard
          label="Inventory Items"
          value={summary.total_inventory_items}
        />
        <StatCard label="Total Stock" value={summary.total_stock} />
        <StatCard
          label="Low Stock Items"
          value={summary.low_stock_items}
          highlight
        />
      </section>

      <section className="grid grid-cols-1 sm:grid-cols-4 gap-4">
        <StatCard label="Emails" value={summary.total_emails} />
        <StatCard
          label="Processed Emails"
          value={summary.processed_emails}
        />
        <StatCard label="Order Emails" value={summary.order_emails} />
        <StatCard label="Inquiry Emails" value={summary.inquiry_emails} />
      </section>
    </div>
  );
}

function StatCard({
  label,
  value,
  highlight,
}: {
  label: string;
  value: number;
  highlight?: boolean;
}) {
  return (
    <div
      className={`rounded-2xl border bg-white px-4 py-3 shadow-sm ${
        highlight ? "border-amber-300" : "border-slate-200"
      }`}
    >
      <p className="text-xs text-slate-500 mb-1">{label}</p>
      <p className="text-xl font-semibold text-slate-800">{value}</p>
    </div>
  );
}