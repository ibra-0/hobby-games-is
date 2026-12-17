import { LogIn } from "lucide-react";
import { useState, type FormEvent } from "react";
import { requestApi } from "../../services/api";

export type Role = "customer" | "employee" | "manager";

type Account = {
  id: string;
  email: string;
  display_name: string;
  role: Role;
};

export type Session = {
  access_token: string;
  account: Account;
};

export function LoginPage({ onLogin }: { onLogin: (session: Session) => void }) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    setPending(true);
    setError("");
    try {
      const session = await requestApi<Session>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email: fields.get("email"), password: fields.get("password") }),
      });
      onLogin(session);
    } catch {
      setError("Unable to sign in. Check your email and password, then try again.");
    } finally {
      setPending(false);
    }
  }

  return (
    <section className="hg-feature account-login" aria-labelledby="login-title">
      <form className="hg-panel finder-form" onSubmit={signIn}>
        <h1 id="login-title">Sign in</h1>
        <label>
          Email
          <input name="email" type="email" autoComplete="username" maxLength={254} required />
        </label>
        <label>
          Password
          <input name="password" type="password" autoComplete="current-password" maxLength={256} required />
        </label>
        {error && <p className="hg-error" role="alert">{error}</p>}
        <button className="hg-button hg-primary" disabled={pending}>
          <LogIn size={18} aria-hidden="true" /> {pending ? "Signing in…" : "Sign in"}
        </button>
      </form>
    </section>
  );
}
