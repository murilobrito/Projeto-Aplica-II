import tempfile
import uuid
from pathlib import Path

# Formato pelo conteúdo, nunca pelo nome que o cliente mandou: um ".html" enviado como
# foto seria servido como página pela própria API.
_ASSINATURAS = (
    (b"\xff\xd8\xff", ".jpg"),
    (b"\x89PNG\r\n\x1a\n", ".png"),
)


def _pasta_de_fotos() -> Path:
    destino = Path(__file__).resolve().parent.parent / "uploads"
    try:
        destino.mkdir(parents=True, exist_ok=True)
        return destino
    except OSError:
        # disco só de leitura (Vercel): as fotos ficam na área temporária da instância
        temporaria = Path(tempfile.gettempdir()) / "uploads"
        temporaria.mkdir(parents=True, exist_ok=True)
        return temporaria


PASTA_UPLOADS = _pasta_de_fotos()


def extensao_da_imagem(conteudo: bytes) -> str | None:
    for assinatura, extensao in _ASSINATURAS:
        if conteudo.startswith(assinatura):
            return extensao
    if conteudo[:4] == b"RIFF" and conteudo[8:12] == b"WEBP":
        return ".webp"
    return None


def salvar_foto(conteudo: bytes, extensao: str) -> str:
    """Grava a foto capturada e devolve um caminho relativo para guardar no banco."""
    PASTA_UPLOADS.mkdir(parents=True, exist_ok=True)
    nome = f"{uuid.uuid4().hex}{extensao}"
    (PASTA_UPLOADS / nome).write_bytes(conteudo)
    return f"uploads/{nome}"
