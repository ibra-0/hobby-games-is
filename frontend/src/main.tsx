import { ChartNoAxesCombined, ClipboardList, Dices, Gamepad2, LogIn, LogOut, Store, UserRound } from "lucide-react";
import Shop from "./features/shop/Shop";
import { lazy, StrictMode, Suspense, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { LoginPage, type Role, type Session } from "./features/auth/LoginPage";
import { CustomerProfile } from "./features/crm/CrmPages";
import { StaffWorkspace } from "./features/inventory/StaffWorkspace";
import { GameFinder } from "./features/recommendations/GameFinder";
import "@fontsource-variable/inter";
import "./styles.css";
import "./features/auth/account.css";

const Dashboard = lazy(() =>
  import("./features/dashboard/Dashboard").then(({ Dashboard }) => ({ default: Dashboard })),
);

const rolePages = {
  customer: { id: "profile", label: "My account", icon: UserRound },
  employee: { id: "orders", label: "Staff workspace", icon: ClipboardList },
  manager: { id: "dashboard", label: "Manager dashboard", icon: ChartNoAxesCombined },
} satisfies Record<Role, { id: string; label: string; icon: typeof UserRound }>;

function App() {
  const [hash, setHash] = useState(() => window.location.hash);
  const [session, setSession] = useState<Session | null>(null);
  const [signingOut, setSigningOut] = useState(false);
  const [sessionError, setSessionError] = useState("");
  const rolePage = session ? rolePages[session.account.role] : undefined;
  const customer = session?.account.role === "customer";
  const view = hash === "#game-finder" ? "game-finder"
    : customer && hash !== "#profile" ? "shop" : (rolePage?.id ?? "login");
  const gameId = hash.startsWith("#shop/game/") ? hash.slice(11) : "";

  useEffect(() => {
    const updateHash = () => setHash(window.location.hash);
    window.addEventListener("hashchange", updateHash);
    return () => window.removeEventListener("hashchange", updateHash);
  }, []);

  async function signOut() {
    if (!session) return;
    setSigningOut(true);
    setSessionError("");
    try {
      const response = await fetch("/api/auth/logout", {
        method: "POST",
        headers: { Authorization: `Bearer ${session.access_token}` },
      });
      if (!response.ok) throw new Error("Logout failed");
      setSession(null);
      window.location.hash = "login";
    } catch {
      setSessionError("Unable to sign out. Try again.");
    } finally {
      setSigningOut(false);
    }
  }

  const RoleIcon = rolePage?.icon;
  return (
    <div className="hg-app">
      <header className="app-header">
        <div className="app-header-inner">
          <div className="app-brand"><Gamepad2 size={22} aria-hidden="true" /> Hobby Games</div>
          <nav className="app-nav" aria-label="Main navigation">
            {customer && <a href="#shop" aria-current={view === "shop" ? "page" : undefined}>
              <Store size={17} aria-hidden="true" /> Shop
            </a>}
            {rolePage && RoleIcon && (
              <a href={`#${rolePage.id}`} aria-current={view === rolePage.id ? "page" : undefined}>
                <RoleIcon size={17} aria-hidden="true" /> {rolePage.label}
              </a>
            )}
            <a href="#game-finder" aria-current={view === "game-finder" ? "page" : undefined}>
              <Dices size={17} aria-hidden="true" /> Game finder
            </a>
            {session ? (
              <button type="button" className="hg-button account-logout" onClick={signOut} disabled={signingOut}>
                <LogOut size={17} aria-hidden="true" /> Sign out
              </button>
            ) : (
              <a href="#login" aria-current={view === "login" ? "page" : undefined}>
                <LogIn size={17} aria-hidden="true" /> Sign in
              </a>
            )}
          </nav>
        </div>
      </header>
      <main className="app-main" id={view}>
        {sessionError && <p className="hg-feature hg-error account-session-error" role="alert">{sessionError}</p>}
        <Suspense fallback={<p className="hg-empty" role="status">Loading…</p>}>
          {view === "game-finder" && <GameFinder accessToken={session?.access_token}
            onSelectGame={customer ? (id) => { window.location.hash = "shop/game/" + id; } : undefined} />}
          {customer && <div hidden={view !== "shop"}>
            <Shop accessToken={session.access_token} active={view === "shop"} gameId={gameId}
              tab={hash === "#shop/cart" ? "Cart" : hash === "#shop/orders" ? "Orders" : "Catalog"} />
          </div>}
          {view === "login" && <LoginPage onLogin={(nextSession) => {
            setSession(nextSession);
            window.location.hash = nextSession.account.role === "customer" ? "shop" : rolePages[nextSession.account.role].id;
          }} />}
          {session && view === "profile" && <CustomerProfile accessToken={session.access_token} />}
          {session?.account.role === "employee" && view === "orders" && <StaffWorkspace accessToken={session.access_token} />}
          {session && view === "dashboard" && <Dashboard accessToken={session.access_token} />}
        </Suspense>
      </main>
    </div>
  );
}

const root = document.getElementById("root");
if (root) createRoot(root).render(<StrictMode><App /></StrictMode>);
