import time
from werkzeug.security import check_password_hash
from app.persistencia.database import get_connection

MAX_TENTATIVAS = 5
BLOQUEIO_SEGUNDOS = 60
_tentativas_falhas: dict[str, list[float]] = {}


def usuario_bloqueado(username: str) -> bool:
    agora = time.time()
    historico = [t for t in _tentativas_falhas.get(username, []) if agora - t < BLOQUEIO_SEGUNDOS]
    _tentativas_falhas[username] = historico
    return len(historico) >= MAX_TENTATIVAS


def autenticar_usuario(db_path: str, username: str, senha: str) -> tuple[bool, str, dict | None]:
    user_clean = (username or "").strip()
    if not user_clean or not senha:
        return False, "Informe usuário e senha para acessar.", None

    if usuario_bloqueado(user_clean):
        return False, "Muitas tentativas inválidas. Aguarde 1 minuto para tentar novamente.", None

    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT id_usuario, username, senha_hash FROM usuario WHERE username = ?",
            (user_clean,),
        ).fetchone()

    if row and check_password_hash(row["senha_hash"], senha):
        _tentativas_falhas.pop(user_clean, None)
        return True, "Autenticação realizada com sucesso.", {
            "id_usuario": row["id_usuario"],
            "username": row["username"],
        }

    _tentativas_falhas.setdefault(user_clean, []).append(time.time())
    return False, "Usuário ou senha inválidos.", None
