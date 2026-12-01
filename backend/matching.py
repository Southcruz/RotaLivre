"""Política de compatibilidade compartilhada pela busca e pelo envio de proposta."""
from .repository import database
from .schemas import normalize_locality

CANDIDATES = """
    SELECT c.*,t.origin AS trip_origin,t.destination AS trip_destination
    FROM cargo c JOIN trips t
      ON c.weight <= t.weight AND c.volume <= t.volume
    LEFT JOIN cargo_details cd ON cd.cargo=c.id
    LEFT JOIN trip_details td ON td.trip=t.id
    WHERE c.owner<>t.owner AND c.open=1 AND t.id = ? AND t.owner = ?
      AND (cd.pickup IS NULL OR td.departure IS NULL OR cd.pickup=td.departure)
      AND (cd.pickup IS NULL OR cd.pickup>=CAST(CURRENT_DATE AS TEXT))
      AND (td.departure IS NULL OR td.departure>=CAST(CURRENT_DATE AS TEXT))
"""


def _same_route(row):
    return (normalize_locality(row["origin"]) == normalize_locality(row["trip_origin"])
            and normalize_locality(row["destination"]) == normalize_locality(row["trip_destination"]))


def list_matches(trip, owner):
    with database() as query:
        found = [dict(row) for row in query(CANDIDATES + " ORDER BY c.id", (trip, owner))]
    matches = []
    for row in found:
        if _same_route(row):
            row.pop("trip_origin", None)
            row.pop("trip_destination", None)
            matches.append(row)
    return matches


def compatible(query, trip, owner, cargo):
    found = query(CANDIDATES + " AND c.id = ?", (trip, owner, cargo)).fetchone()
    return found is not None and _same_route(found)
