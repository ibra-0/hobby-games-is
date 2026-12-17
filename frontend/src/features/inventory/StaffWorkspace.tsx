import { CheckCircle2, ClipboardList, Package, RefreshCw, Search, TriangleAlert, Truck } from "lucide-react";
import { useState, type ReactNode } from "react";
import { formatMoney, requestApi } from "../../services/api";
import { useApiResource } from "../../services/useApiResource";
import "./staff.css";

type OrderStatus = "pending" | "paid" | "processing" | "ready";
type NextStatus = "processing" | "ready" | "completed";

interface Order {
  id: string;
  created_at: string;
  status: OrderStatus;
  total_amount: number;
  customer_name: string | null;
  items: { product_id: string; name: string; quantity: number; unit_price: number }[];
}

interface StockRow {
  product_id: string;
  name: string;
  stock_quantity: number;
  min_stock: number;
  target_stock: number;
  supplier_name: string | null;
  supplier_id: string | null;
  delivery_days: number | null;
  low_stock: boolean;
  reorder_quantity: number;
  incoming_quantity: number;
  purchase_id: string | null;
}

interface Supplier {
  id: string;
  name: string;
  email: string | null;
  phone: string | null;
  delivery_days: number;
  product_count: number;
}

const panels = [
  { id: "orders", label: "Orders", icon: ClipboardList },
  { id: "inventory", label: "Inventory", icon: Package },
  { id: "suppliers", label: "Suppliers", icon: Truck },
] as const;

const steps = {
  pending: { label: "Paid", next: "processing", action: "Start packing", saved: "Order moved to packing." },
  paid: { label: "Paid", next: "processing", action: "Start packing", saved: "Order moved to packing." },
  processing: { label: "Packing", next: "ready", action: "Mark ready", saved: "Order is ready for pickup." },
  ready: { label: "Ready", next: "completed", action: "Mark picked up", saved: "Pickup completed." },
} as const satisfies Record<OrderStatus, { label: string; next: NextStatus; action: string; saved: string }>;

const orderDate = new Intl.DateTimeFormat("en-KZ", {
  dateStyle: "medium",
  timeStyle: "short",
  timeZone: "Asia/Almaty",
});

function days(value: number) {
  return `${value} ${value === 1 ? "day" : "days"}`;
}

type Feedback = { status: "success" | "error"; message: string };

function useStaffAction(accessToken: string, reload: () => void) {
  const [saving, setSaving] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<Feedback | null>(null);

  async function run(key: string, path: string, method: "POST" | "PATCH", message: string, body?: object) {
    setSaving(key);
    setFeedback(null);
    try {
      await requestApi(path, { accessToken, method, body: body && JSON.stringify(body) });
      setFeedback({ status: "success", message });
      reload();
    } catch (error) {
      setFeedback({ status: "error", message: error instanceof Error ? error.message : "Could not save changes." });
    } finally {
      setSaving(null);
    }
  }

  return { run, saving, feedback };
}

function FeedbackMessage({ feedback }: { feedback: Feedback | null }) {
  if (!feedback) return null;
  if (feedback.status === "error") return <p className="hg-error" role="alert">{feedback.message}</p>;
  return <p className="staff-feedback" role="status"><CheckCircle2 size={18} aria-hidden="true" />{feedback.message}</p>;
}

function SectionHeading({ title, reload, disabled, children }: {
  title: string;
  reload: () => void;
  disabled?: boolean;
  children?: ReactNode;
}) {
  return (
    <div className="staff-heading">
      <div><h2>{title}</h2>{children}</div>
      <button type="button" className="hg-button hg-secondary" onClick={reload} disabled={disabled}>
        <RefreshCw size={16} aria-hidden="true" /> Refresh
      </button>
    </div>
  );
}

function StaffOrders({ accessToken }: { accessToken: string }) {
  const [query, setQuery] = useState("");
  const { resource, reload } = useApiResource<Order[]>("/erp/orders/queue", accessToken);
  const { run, saving, feedback } = useStaffAction(accessToken, reload);
  const needle = query.trim().toLowerCase();
  const orders = resource.status === "ready" ? resource.data : [];
  const matches = orders.filter((order) => [
    order.id, order.customer_name ?? "", ...order.items.map((item) => item.name),
  ].some((value) => value.toLowerCase().includes(needle)));

  return (
    <section className="hg-panel staff-panel">
      <SectionHeading title="Pickup orders" reload={reload} disabled={saving !== null}>
        <p className="hg-muted">Paid orders, oldest first.</p>
      </SectionHeading>
      {resource.status === "loading" && <p className="hg-empty" role="status">Loading orders…</p>}
      {resource.status === "error" && <p className="hg-error" role="alert">{resource.message}</p>}
      <FeedbackMessage feedback={feedback} />
      {resource.status === "ready" && <>
        <ol className="staff-stages" aria-label="Pickup stages">
          <li><strong>{orders.filter((order) => order.status === "paid" || order.status === "pending").length}</strong> Paid</li>
          <li><strong>{orders.filter((order) => order.status === "processing").length}</strong> Packing</li>
          <li><strong>{orders.filter((order) => order.status === "ready").length}</strong> Ready</li>
        </ol>
        <label className="staff-search">
          <span>Find an order</span>
          <span className="staff-search-field">
            <Search size={17} aria-hidden="true" />
            <input type="search" value={query} onChange={(event) => setQuery(event.target.value)}
              placeholder="Order ID, customer, or game" />
          </span>
        </label>
        {matches.length ? <ul className="staff-order-list">
          {matches.map((order) => {
            const stage = steps[order.status];
            const reference = order.id.slice(-8).toUpperCase();
            return (
              <li key={order.id} className="staff-order">
                <div className="staff-order-summary">
                  <strong title={order.id}>#{reference}</strong>
                  <span className="hg-muted">{order.customer_name || "Pickup customer"}</span>
                  <time className="hg-muted" dateTime={order.created_at}>{orderDate.format(new Date(order.created_at))}</time>
                </div>
                <ul className="staff-order-items" aria-label={`Items in order ${reference}`}>
                  {order.items.map((item, index) => (
                    <li key={`${item.product_id}-${index}`}><span>{item.quantity} ×</span> {item.name}</li>
                  ))}
                  {order.items.length === 0 && <li className="hg-muted">No item details</li>}
                </ul>
                <div className="staff-order-stage">
                  <span className={`staff-pill staff-stage-${order.status}`}>{stage.label}</span>
                  <strong>{formatMoney(order.total_amount)}</strong>
                </div>
                <button className="hg-button hg-primary" type="button" disabled={saving !== null}
                  aria-label={`${stage.action} for order ${reference}`}
                  onClick={() => run(order.id, `/orders/${order.id}/status`, "PATCH", stage.saved, { status: stage.next })}>
                  {saving === order.id ? "Saving…" : stage.action}
                </button>
              </li>
            );
          })}
        </ul> : <p className="hg-empty">{orders.length ? "No orders match your search." : "No paid orders awaiting pickup."}</p>}
      </>}
    </section>
  );
}

function Inventory({ accessToken }: { accessToken: string }) {
  const [lowOnly, setLowOnly] = useState(false);
  const { resource, reload } = useApiResource<StockRow[]>("/inventory", accessToken);
  const { run, saving, feedback } = useStaffAction(accessToken, reload);
  const stock = resource.status === "ready" ? resource.data : [];
  const lowStock = stock.filter((item) => item.low_stock);
  const rows = lowOnly ? lowStock : stock;

  function changePurchase(item: StockRow) {
    if (item.purchase_id) {
      return run(item.product_id, `/inventory/reorder/${item.purchase_id}/receive`, "POST",
        `Received ${item.incoming_quantity} of ${item.name}.`);
    }
    return run(item.product_id, "/inventory/reorder", "POST", `Recorded ${item.reorder_quantity} incoming for ${item.name}.`, {
      product_id: item.product_id, quantity: item.reorder_quantity,
    });
  }

  return (
    <section className="hg-panel staff-panel">
      <SectionHeading title="Stock and replenishment" reload={reload} disabled={saving !== null}>
        <p className="hg-muted">Record reorders after placing them with your supplier.</p>
      </SectionHeading>
      {resource.status === "loading" && <p className="hg-empty" role="status">Loading inventory…</p>}
      {resource.status === "error" && <p className="hg-error" role="alert">{resource.message}</p>}
      <FeedbackMessage feedback={feedback} />
      {resource.status === "ready" && <>
        <div className="staff-stock-toolbar">
          <p className={lowStock.length ? "staff-stock-alert" : "staff-feedback"} role="status">
            {lowStock.length ? <TriangleAlert size={18} aria-hidden="true" /> : <CheckCircle2 size={18} aria-hidden="true" />}
            {lowStock.length ? `${lowStock.length} ${lowStock.length === 1 ? "game needs" : "games need"} restocking` : "No low-stock games"}
          </p>
          <label className="staff-checkbox"><input type="checkbox" checked={lowOnly}
            onChange={(event) => setLowOnly(event.target.checked)} /> Low stock only</label>
        </div>
        {rows.length ? (
          <div className="staff-table-wrap">
            <table className="staff-table" role="table" aria-label="Inventory list">
              <thead role="rowgroup"><tr role="row">
                <th role="columnheader" scope="col">Game</th><th role="columnheader" scope="col">In stock</th>
                <th role="columnheader" scope="col">Minimum / target</th><th role="columnheader" scope="col">Supplier</th>
                <th role="columnheader" scope="col">Replenishment</th><th role="columnheader" scope="col">Action</th>
              </tr></thead>
              <tbody role="rowgroup">{rows.map((item) => {
                const canOrder = item.supplier_id && item.reorder_quantity > 0;
                return (
                  <tr role="row" key={item.product_id}>
                    <th scope="row" role="rowheader">{item.name}</th>
                    <td role="cell"><span className="staff-mobile-label" aria-hidden="true">In stock</span>
                      <span className={item.low_stock ? "staff-pill staff-pill-low" : undefined}>
                      {item.stock_quantity}{item.low_stock && " · Low"}
                    </span></td>
                    <td role="cell"><span className="staff-mobile-label" aria-hidden="true">Minimum / target</span>
                      {item.min_stock} / {item.target_stock}</td>
                    <td role="cell"><span className="staff-mobile-label" aria-hidden="true">Supplier</span>
                      {item.supplier_name || "Unassigned"}
                      {item.delivery_days !== null && <span className="staff-cell-note">{days(item.delivery_days)}</span>}
                    </td>
                    <td role="cell"><span className="staff-mobile-label" aria-hidden="true">Replenishment</span>
                      {item.purchase_id ? `${item.incoming_quantity} incoming` :
                      item.reorder_quantity > 0 ? `Order ${item.reorder_quantity}` : "—"}</td>
                    <td role="cell" className="staff-table-action">{item.purchase_id || canOrder ? (
                      <button type="button" className="hg-button hg-secondary" disabled={saving !== null}
                        aria-label={`${item.purchase_id ? "Receive stock" : "Record reorder"} for ${item.name}`}
                        onClick={() => changePurchase(item)}>
                        {saving === item.product_id ? "Saving…" : item.purchase_id ? "Receive stock" : "Record reorder"}
                      </button>
                    ) : null}</td>
                  </tr>
                );
              })}</tbody>
            </table>
          </div>
        ) : <p className="hg-empty">{lowOnly ? "No games are at or below their minimum." : "No games in inventory yet."}</p>}
      </>}
    </section>
  );
}

function Suppliers({ accessToken }: { accessToken: string }) {
  const { resource, reload } = useApiResource<Supplier[]>("/suppliers", accessToken);
  return (
    <section className="hg-panel staff-panel">
      <SectionHeading title="Supplier directory" reload={reload} />
      {resource.status === "loading" && <p className="hg-empty" role="status">Loading suppliers…</p>}
      {resource.status === "error" && <p className="hg-error" role="alert">{resource.message}</p>}
      {resource.status === "ready" && (resource.data.length ? (
        <ul className="staff-supplier-list">
          {resource.data.map((supplier) => (
            <li key={supplier.id}>
              <div><h3>{supplier.name}</h3><span className="hg-muted">
                {supplier.product_count} {supplier.product_count === 1 ? "game" : "games"}
              </span></div>
              <div className="staff-contact">
                {supplier.email && <a href={`mailto:${supplier.email}`}>{supplier.email}</a>}
                {supplier.phone && <a href={`tel:${supplier.phone}`}>{supplier.phone}</a>}
                {!supplier.email && !supplier.phone && <span className="hg-muted">No contact details</span>}
              </div>
              <span className="staff-lead-time"><Truck size={17} aria-hidden="true" /> {days(supplier.delivery_days)} lead time</span>
            </li>
          ))}
        </ul>
      ) : <p className="hg-empty">No suppliers in the directory yet.</p>)}
    </section>
  );
}

export function StaffWorkspace({ accessToken }: { accessToken: string }) {
  const [panel, setPanel] = useState<(typeof panels)[number]["id"]>("orders");

  return (
    <section className="hg-feature staff-workspace">
      <h1>Staff workspace</h1>
      <nav className="staff-nav" aria-label="Staff workspace sections">
        {panels.map(({ id, label, icon: Icon }) => (
          <button type="button" key={id} className="hg-button" aria-pressed={panel === id} onClick={() => setPanel(id)}>
            <Icon size={17} aria-hidden="true" />{label}
          </button>
        ))}
      </nav>
      {panel === "orders" && <StaffOrders accessToken={accessToken} />}
      {panel === "inventory" && <Inventory accessToken={accessToken} />}
      {panel === "suppliers" && <Suppliers accessToken={accessToken} />}
    </section>
  );
}
