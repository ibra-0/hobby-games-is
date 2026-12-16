import { ChartNoAxesCombined, Dices, Gamepad2 } from "lucide-react";
import { lazy, StrictMode, Suspense, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { GameFinder } from "./features/recommendations/GameFinder";
import "@fontsource-variable/inter";
import "./styles.css";
import Shop from "./features/shop/Shop";

const Dashboard = lazy(() =>
  import("./features/dashboard/Dashboard").then(({ Dashboard }) => ({ default: Dashboard })),
);

function currentView() {
  if (window.location.hash === "#shop") return "shop";
  return window.location.hash === "#game-finder" ? "game-finder" : "dashboard";
}

function App() {
  const [view, setView] = useState(currentView);

  useEffect(() => {
    const updateView = () => setView(currentView());
    window.addEventListener("hashchange", updateView);
    return () => window.removeEventListener("hashchange", updateView);
  }, []);

  return (
    <div className="hg-app">
      <header className="app-header">
        <div className="app-header-inner">
          <div className="app-brand"><Gamepad2 size={22} aria-hidden="true" /> Hobby Games</div>
          <nav className="app-nav" aria-label="Main navigation">
            <a href="#shop" aria-current={view === "shop" ? "page" : undefined}>Shop</a>
            <a href="#dashboard" aria-current={view === "dashboard" ? "page" : undefined}>
              <ChartNoAxesCombined size={17} aria-hidden="true" /> Manager dashboard
            </a>
            <a href="#game-finder" aria-current={view === "game-finder" ? "page" : undefined}>
              <Dices size={17} aria-hidden="true" /> Game finder
            </a>
          </nav>
        </div>
      </header>
      <main className="app-main" id={view}>
        <Suspense fallback={<p className="hg-empty" role="status">Loading the dashboard…</p>}>
          {view === "shop" ? <Shop /> : view === "dashboard" ? <Dashboard /> : <GameFinder />}
        </Suspense>
      </main>
    </div>
  );
}

const root = document.getElementById("root");
if (root) createRoot(root).render(<StrictMode><App /></StrictMode>);
