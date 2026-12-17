import { CircleDollarSign, ClipboardList, Package, RefreshCw, ShoppingCart } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatCount, formatMoney } from "../../services/api";
import { useApiResource } from "../../services/useApiResource";

interface DashboardData {
  total_revenue: number;
  total_paid_orders: number;
  average_order_value: number;
  low_stock_products: number;
  sales: { date: string; revenue: number }[];
  low_stock: { name: string; stock_quantity: number; min_stock: number; target_stock: number; incoming_quantity?: number }[];
}

const shortDate = new Intl.DateTimeFormat("en", { month: "short", day: "numeric", timeZone: "UTC" });
const compactCount = new Intl.NumberFormat("en", { notation: "compact" });

function formatSalesDate(date: string) {
  return shortDate.format(new Date(date));
}

function SalesChart({ sales }: { sales: DashboardData["sales"] }) {
  return (
    <section className="sales-panel hg-panel" aria-labelledby="sales-title">
      <h2 id="sales-title">Daily sales</h2>
      <p className="hg-muted">Use paid revenue by date to decide when to schedule promotions.</p>
      {sales.length ? (
        <div className="sales-chart pt-5">
          <ResponsiveContainer width="100%" height="100%" minWidth={0}>
            <BarChart data={sales} margin={{ top: 4, right: 6, bottom: 4, left: 0 }}>
              <CartesianGrid stroke="#e8ebee" vertical={false} />
              <XAxis
                dataKey="date"
                tickFormatter={formatSalesDate}
                minTickGap={30}
                axisLine={false}
                tickLine={false}
                tickMargin={9}
                tick={{ fill: "#596577", fontSize: 12 }}
              />
              <YAxis
                tickFormatter={(value: number) => compactCount.format(value)}
                axisLine={false}
                tickLine={false}
                tickMargin={8}
                width={42}
                tick={{ fill: "#596577", fontSize: 12 }}
              />
              <Tooltip
                formatter={(value) => formatMoney(Number(value))}
                labelFormatter={(label) => formatSalesDate(String(label))}
                cursor={{ fill: "#f7e9eb" }}
              />
              <Bar
                name="Paid revenue"
                dataKey="revenue"
                fill="#E63946"
                radius={[4, 4, 0, 0]}
                maxBarSize={42}
                isAnimationActive={false}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <p className="hg-empty">Daily revenue appears after the first paid order.</p>
      )}
    </section>
  );
}

function StockWatch({ stock }: { stock: DashboardData["low_stock"] }) {
  return (
    <section className="hg-panel stock-panel" aria-labelledby="stock-title">
      <h2 id="stock-title">Stock watch</h2>
      <p className="hg-muted">Prioritize games at or below their reorder threshold.</p>
      {stock.length ? (
        <div className="overflow-x-auto">
          <table className="stock-table">
            <thead>
              <tr>
                <th scope="col">Game</th>
                <th scope="col">In stock</th>
                <th scope="col">Replenishment</th>
              </tr>
            </thead>
            <tbody>
              {stock.map((item) => (
                <tr key={item.name}>
                  <th scope="row">{item.name}</th>
                  <td><span className="stock-count">{item.stock_quantity}</span></td>
                  <td>{item.incoming_quantity
                    ? `${item.incoming_quantity} incoming`
                    : `Order ${Math.max(0, item.target_stock - item.stock_quantity)}`}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="hg-empty">All stock levels are above their reorder thresholds.</p>
      )}
    </section>
  );
}

export function Dashboard({ accessToken }: { accessToken?: string }) {
  const { resource, reload } = useApiResource<DashboardData>("/dashboard", accessToken);

  return (
    <div className="hg-feature space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1>Sales overview</h1>
          <p className="hg-muted">Track paid orders and see which games need replenishment.</p>
        </div>
        <button
          className="hg-button hg-secondary"
          onClick={reload}
          disabled={resource.status === "loading"}
          type="button"
        >
          <RefreshCw size={16} aria-hidden="true" /> Refresh data
        </button>
      </header>
      {resource.status === "loading" && <p className="hg-empty" role="status">Loading sales and stock…</p>}
      {resource.status === "error" && <p className="hg-error" role="alert">{resource.message}</p>}
      {resource.status === "ready" && <DashboardContent data={resource.data} />}
    </div>
  );
}

function DashboardContent({ data }: { data: DashboardData }) {
  const metrics = [
    { Icon: CircleDollarSign, name: "Total revenue", value: formatMoney(data.total_revenue), note: "Plan purchasing within sales revenue." },
    { Icon: ClipboardList, name: "Paid orders", value: formatCount.format(data.total_paid_orders), note: "Plan staff coverage for order volume." },
    { Icon: ShoppingCart, name: "Average order value", value: formatMoney(data.average_order_value), note: "Decide when to test a bundle offer." },
    { Icon: Package, name: "Low stock products", value: formatCount.format(data.low_stock_products), note: "Identify items to replenish first." },
  ];

  return (
    <>
      <dl className="metrics-grid" aria-label="Key performance indicators">
        {metrics.map(({ Icon, name, value, note }) => (
          <div className="metric" key={name}>
            <dt><Icon size={17} aria-hidden="true" /> {name}</dt>
            <dd className="metric-value">{value}</dd>
            <dd className="metric-note">{note}</dd>
          </div>
        ))}
      </dl>
      <div className="dashboard-grid">
        <SalesChart sales={data.sales} />
        <StockWatch stock={data.low_stock} />
      </div>
    </>
  );
}
