from .repository import database


def for_user(owner):
    with database() as q:
        def rows(sql,args):
            return [dict(r) for r in q(sql,args)]
        return {"cargo":rows("SELECT * FROM cargo WHERE owner=? ORDER BY id",(owner,)),
                "trips":rows("SELECT * FROM trips WHERE owner=? ORDER BY id",(owner,)),
                "offers":rows("""SELECT o.*,c.origin,c.destination,t.vehicle,
                CASE WHEN tr.offer=o.id THEN 'Aceita' WHEN c.open=0 THEN 'Encerrada' ELSE 'Pendente' END AS status
                FROM offers o JOIN cargo c ON c.id=o.cargo JOIN trips t ON t.id=o.trip
                LEFT JOIN transports tr ON tr.cargo=c.id WHERE c.owner=? OR t.owner=? ORDER BY o.id""",(owner,owner))}
