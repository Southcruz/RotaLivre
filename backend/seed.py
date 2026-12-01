from .repository import database, migrate

def seed():
    migrate()
    with database() as q:
        # Conta técnica sem credencial utilizável. A turma cria suas contas pela interface.
        q("INSERT INTO users VALUES (?,?,?,?) ON CONFLICT(email) DO NOTHING",
          ("demo-owner","exemplo@rota.invalid","00."+"0"*64,"solicitante"))
        q("""INSERT INTO cargo VALUES (?,?,?,?,?,?,1) ON CONFLICT(id) DO NOTHING""",
          ("demo-carga","demo-owner","arapiraca","maceió",80,120))

if __name__=="__main__":
    seed()
