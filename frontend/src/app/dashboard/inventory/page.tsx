// frontend/src/app/dashboard/inventory/page.tsx
"use client";

import { useEffect, useState } from "react";
import { fetchInventory } from "@/lib/api";

type InventoryItem = {
  product_id: string;
  name: string;
  description?: string;
  quantity: number;
  price: number;
};

export default function InventoryPage() {
  const [items, setItems] = useState<InventoryItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const data = await fetchInventory();
        setItems(data);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading) {
    return <div className="text-sm text-slate-500">Loading inventory...</div>;
  }

  return (
    <div>
      <h1 className="text-xl font-semibold text-slate-800 mb-4">Inventory</h1>
      <div className="overflow-auto rounded-xl border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full text-sm">
          <thead className="bg-slate-50 text-slate-600">
            <tr>
              <th className="px-4 py-2 text-left font-medium">Product ID</th>
              <th className="px-4 py-2 text-left font-medium">Name</th>
              <th className="px-4 py-2 text-left font-medium">Description</th>
              <th className="px-4 py-2 text-right font-medium">Quantity</th>
              <th className="px-4 py-2 text-right font-medium">Price</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr
                key={item.product_id}
                className="border-t border-slate-100 hover:bg-slate-50"
              >
                <td className="px-4 py-2">{item.product_id}</td>
                <td className="px-4 py-2">{item.name}</td>
                <td className="px-4 py-2 text-slate-500">
                  {item.description || "-"}
                </td>
                <td className="px-4 py-2 text-right">{item.quantity}</td>
                <td className="px-4 py-2 text-right">
                  ${item.price.toFixed(2)}
                </td>
              </tr>
            ))}
            {items.length === 0 && (
              <tr>
                <td
                  colSpan={5}
                  className="px-4 py-6 text-center text-slate-500"
                >
                  No inventory items found.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}