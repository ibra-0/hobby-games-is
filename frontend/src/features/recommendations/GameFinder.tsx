import { Clock3, Dices, Search } from "lucide-react";
import { useState, type FormEvent } from "react";
import { formatMoney, requestApi } from "../../services/api";
import { useApiResource } from "../../services/useApiResource";

type Difficulty = "easy" | "medium" | "hard";

interface Product {
  id: string;
  name: string;
  category: string;
  price: number;
  stock_quantity: number;
}

interface Recommendation {
  id: string;
  name: string;
  category: string;
  price: number;
  play_time_minutes: number;
  difficulty: Difficulty;
  reason: string;
}

type SearchResult =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "done"; games: Recommendation[] }
  | { status: "error"; message: string };

interface GameFinderProps {
  accessToken?: string;
  onSelectGame?: (id: string) => void;
}

export function GameFinder({ accessToken, onSelectGame }: GameFinderProps) {
  const products = useApiResource<Product[]>("/products", accessToken);
  const [result, setResult] = useState<SearchResult>({ status: "idle" });

  async function findGames(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    setResult({ status: "loading" });

    const criteria = {
      players: Number(fields.get("players")),
      max_minutes: Number(fields.get("max_minutes")),
      budget: Number(fields.get("budget")),
      favorite_id: fields.get("favorite_id") || null,
      difficulty: fields.get("difficulty") || null,
    };

    try {
      const games = await requestApi<Recommendation[]>("/recommendations", {
        accessToken,
        method: "POST",
        body: JSON.stringify(criteria),
      });
      setResult({ status: "done", games });
    } catch (error) {
      const message = error instanceof Error ? error.message : "Could not load game recommendations.";
      setResult({ status: "error", message });
    }
  }

  return (
    <div className="hg-feature space-y-6">
      <header>
        <h1>Find a game for tonight</h1>
        <p className="hg-muted">Get in-stock picks for your group, time and budget.</p>
      </header>
      <div className="finder-grid">
        <form className="hg-panel finder-form" onSubmit={findGames}>
          <h2>Your game night</h2>
          <div className="grid grid-cols-2 gap-3">
            <label>
              Players
              <input type="number" name="players" min="1" defaultValue="4" required />
            </label>
            <label>
              Time limit (min)
              <input type="number" name="max_minutes" min="1" defaultValue="45" required />
            </label>
          </div>
          <label>
            Budget (₸)
            <input type="number" name="budget" min="0" step="0.01" defaultValue="15000" required />
          </label>
          <label>
            Difficulty
            <select name="difficulty" defaultValue="">
              <option value="">Any difficulty</option>
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
            </select>
          </label>
          <label>
            Favorite game (optional)
            <select name="favorite_id" defaultValue="" disabled={products.resource.status !== "ready"}>
              <option value="">No preference</option>
              {products.resource.status === "ready" && products.resource.data.map((product) => (
                <option value={product.id} key={product.id}>{product.name}</option>
              ))}
            </select>
          </label>
          {products.resource.status === "loading" && (
            <p className="hg-muted text-sm" role="status">Loading the game catalog…</p>
          )}
          {products.resource.status === "error" && (
            <div className="text-sm">
              <p role="status">The game catalog is unavailable.</p>
              <button type="button" className="hg-text-button" onClick={products.reload}>Retry catalog</button>
            </div>
          )}
          <button className="hg-button hg-primary" type="submit" disabled={result.status === "loading"}>
            <Search size={17} aria-hidden="true" /> {result.status === "loading" ? "Finding games…" : "Find games"}
          </button>
        </form>
        <section className="hg-panel finder-results" aria-labelledby="finder-results-title">
          <h2 id="finder-results-title">Game picks</h2>
          <FinderResults result={result} onSelectGame={onSelectGame} />
        </section>
      </div>
    </div>
  );
}

function FinderResults({ result, onSelectGame }: { result: SearchResult; onSelectGame?: GameFinderProps["onSelectGame"] }) {
  if (result.status === "idle") {
    return (
      <div className="hg-empty finder-empty">
        <Dices size={36} aria-hidden="true" />
        <p>Your game picks will appear here.</p>
      </div>
    );
  }
  if (result.status === "loading") return <p className="hg-empty" role="status">Checking the catalog…</p>;
  if (result.status === "error") return <p className="hg-error" role="alert">{result.message}</p>;
  if (!result.games.length) {
    return (
      <p className="hg-empty" role="status">
        No games in stock match those limits. Try giving yourself more time, increasing the budget or choosing any difficulty.
      </p>
    );
  }

  return (
    <>
      <p className="sr-only" role="status">{result.games.length} game picks found.</p>
      <ul className="game-list">
        {result.games.map((game) => (
          <li key={game.id} className="game-result">
            <div className="flex flex-wrap items-start justify-between gap-x-3 gap-y-1">
              <h3>{game.name}</h3>
              <strong>{formatMoney(game.price)}</strong>
            </div>
            <p className="game-meta">
              <span>{game.category}</span>
              <span><Clock3 size={14} aria-hidden="true" /> {game.play_time_minutes} min</span>
              <span className="capitalize">{game.difficulty}</span>
            </p>
            <p>{game.reason}</p>
            {onSelectGame && (
              <button type="button" className="hg-text-button" onClick={() => onSelectGame(game.id)}>View game</button>
            )}
          </li>
        ))}
      </ul>
    </>
  );
}
