from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field
from sklearn.feature_extraction import DictVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class Preferences(BaseModel):
    players: int = Field(gt=0)
    max_minutes: int = Field(gt=0)
    budget: float = Field(ge=0, allow_inf_nan=False)
    favorite_id: Optional[UUID] = None
    difficulty: Optional[Literal["easy", "medium", "hard"]] = None


def features(game):
    return {
        "genre": game["category"],
        "level": game["difficulty"],
        **{f"mechanic:{m}": 1 for m in game["mechanics"]},
    }


def recommend(games, request):
    reference = next((g for g in games if str(g["id"]) == str(request.favorite_id)), None)
    candidates = [
        g for g in games
        if g is not reference and g["stock_quantity"] > 0
        and g["min_players"] <= request.players <= g["max_players"]
        and g["play_time_minutes"] <= request.max_minutes
        and g["price"] <= request.budget
        and (not request.difficulty or g["difficulty"] == request.difficulty)
    ]
    if not candidates:
        return []

    # Without a favorite, rank by how well the game fills the available time
    # and table capacity, with a preference for lower prices.
    if reference:
        vectors = [features(g) for g in [reference, *candidates]]
    else:
        vectors = [{"time": 1, "capacity": 1, "saving": 1, "bias": 1}]
        for game in candidates:
            vectors.append({
                "time": game["play_time_minutes"] / request.max_minutes,
                "capacity": request.players / game["max_players"],
                "saving": 1 - float(game["price"]) / max(request.budget, 1),
                "bias": 1,
            })
    matrix = DictVectorizer().fit_transform(vectors)
    scores = cosine_similarity(matrix[:1], matrix[1:])[0]
    ranked = sorted(zip(scores, candidates), key=lambda pair: (-pair[0], pair[1]["price"], pair[1]["name"]))
    results = []
    for _, game in ranked[:3]:
        reason = f"Fits {request.players} players and takes {game['play_time_minutes']} minutes."
        if reference:
            similar = sorted(set(game["mechanics"]) & set(reference["mechanics"]))
            if game["category"] == reference["category"]:
                similar.append(game["category"])
            if similar:
                reason = f"Like {reference['name']}, this game features {', '.join(similar)}."
        results.append({**game, "reason": reason})
    return results
