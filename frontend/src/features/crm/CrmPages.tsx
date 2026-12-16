import { useApiResource } from "../../services/useApiResource";
import { formatCount, formatMoney } from "../../services/api";

type Order = {
  id: string;
  created_at: string;
  status: string;
  total_amount: number;
  discount_amount?: number;
};

type Profile = {
  account: { display_name: string; email: string };
  paid_order_count: number;
  customer_group: "new" | "regular";
  reward: { percent: number; status: "locked" | "available" | "reserved" | "redeemed" };
};

const orderDate = new Intl.DateTimeFormat("en-KZ", { dateStyle: "medium", timeZone: "Asia/Almaty" });

function Orders({ path, accessToken, title, empty, showDiscount = false }: {
  path: string;
  accessToken: string;
  title: string;
  empty: string;
  showDiscount?: boolean;
}) {
  const { resource, reload } = useApiResource<Order[]>(path, accessToken);

  return (
    <section className="hg-panel account-orders">
      <div className="account-section-heading">
        <h2>{title}</h2>
        <button className="hg-button hg-secondary" onClick={reload}>Refresh</button>
      </div>
      {resource.status === "loading" && <p className="hg-empty" role="status">Loading orders…</p>}
      {resource.status === "error" && <p className="hg-error" role="alert">{resource.message}</p>}
      {resource.status === "ready" && (resource.data.length === 0 ? (
        <p className="hg-empty">{empty}</p>
      ) : (
        <div className="account-table-wrap">
          <table className="stock-table" aria-label={title}>
            <thead><tr>
              <th scope="col">Order ID</th><th scope="col">Date</th><th scope="col">Status</th>
              {showDiscount && <th scope="col">Discount</th>}
              <th scope="col">Paid total</th>
            </tr></thead>
            <tbody>
              {resource.data.map((order) => (
                <tr key={order.id}>
                  <th scope="row">{order.id}</th>
                  <td><time dateTime={order.created_at}>{orderDate.format(new Date(order.created_at))}</time></td>
                  <td className="account-order-status">{order.status}</td>
                  {showDiscount && <td>{formatMoney(order.discount_amount ?? 0)}</td>}
                  <td>{formatMoney(order.total_amount)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}
    </section>
  );
}

function rewardMessage(reward: Profile["reward"]) {
  switch (reward.status) {
    case "locked": return `Earn ${reward.percent}% off after two paid orders.`;
    case "available": return `${reward.percent}% off your next eligible order.`;
    case "reserved": return `${reward.percent}% off is reserved for an order awaiting payment.`;
    case "redeemed": return `Your ${reward.percent}% discount has been used.`;
  }
}

export function CustomerProfile({ accessToken }: { accessToken: string }) {
  const { resource, reload } = useApiResource<Profile>("/crm/me", accessToken);
  return (
    <section className="hg-feature account-content">
      <h1>My account</h1>
      <section className="hg-panel">
        <div className="account-section-heading">
          <h2>Customer profile</h2>
          <button className="hg-button hg-secondary" onClick={reload}>Refresh</button>
        </div>
        {resource.status === "loading" && <p className="hg-empty" role="status">Loading profile…</p>}
        {resource.status === "error" && <p className="hg-error" role="alert">{resource.message}</p>}
        {resource.status === "ready" && (
          <dl className="account-summary">
            <div><dt>Account</dt><dd>{resource.data.account.display_name}</dd><dd>{resource.data.account.email}</dd></div>
            <div><dt>Customer group</dt><dd>{resource.data.customer_group === "regular" ? "Regular customer" : "New customer"}</dd></div>
            <div><dt>Paid orders</dt><dd>{formatCount.format(resource.data.paid_order_count)}</dd></div>
            <div><dt>Discount</dt><dd>{rewardMessage(resource.data.reward)}</dd></div>
          </dl>
        )}
      </section>
      <Orders path="/crm/me/orders" accessToken={accessToken} title="Purchase history"
        empty="You have no paid orders yet." showDiscount />
    </section>
  );
}

export function OrderQueue({ accessToken }: { accessToken: string }) {
  return (
    <section className="hg-feature account-content">
      <h1>Order processing queue</h1>
      <Orders path="/erp/orders/queue" accessToken={accessToken} title="Orders awaiting fulfillment"
        empty="There are no paid orders awaiting fulfillment." />
    </section>
  );
}
