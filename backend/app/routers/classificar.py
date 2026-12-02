from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlmodel import Session

from app.config import settings
from app.database import get_session
from app.deps import usuario_opcional
from app.inference import get_inference
from app.materiais import MATERIAIS, confianca_para_bolinhas
from app.models import Coleta, Dispositivo, Usuario
from app.schemas import Detection
from app.storage import extensao_da_imagem, salvar_foto

router = APIRouter(tags=["captura"])


@router.post("/classificar", response_model=Detection)
async def classificar(
    file: UploadFile = File(...),
    device_id: int | None = Form(default=None),
    session: Session = Depends(get_session),
    usuario: Usuario | None = Depends(usuario_opcional),
):
    """Recebe a foto, pede a classificação (mock ou modelo real) e registra a coleta.
    Devolve no formato Detection que o front já conhece."""
    conteudo = await file.read(settings.max_upload_bytes + 1)
    if len(conteudo) > settings.max_upload_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Foto grande demais")
    extensao = extensao_da_imagem(conteudo)
    if extensao is None:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Envie uma foto em JPEG, PNG ou WebP")
    resultado = await get_inference().classificar(conteudo)

    # O modelo sinaliza "não reconheci nada" com confiança 0.0 (ex.: apontar para a
    # parede). Nesse caso não registramos coleta e pedimos para o app tentar de novo.
    if resultado.confidence <= 0.0:
        return Detection(
            material="outros",
            title=resultado.title or "Não identificado",
            description="Aproxime o item da câmera e tente de novo.",
            confidence=1,
            detectado=False,
        )

    bolinhas = confianca_para_bolinhas(resultado.confidence)
    descricao = resultado.description or f"{MATERIAIS.get(resultado.material, 'Item')} identificado"
    deteccao = Detection(
        material=resultado.material,
        title=resultado.title,
        description=descricao,
        confidence=bolinhas,
        detectado=True,
    )

    # Sem login (demonstração) a IA responde, mas nada é gravado: a rota é aberta e uma coleta
    # sem cooperativa não entra nos números de ninguém.
    if usuario is None:
        return deteccao

    foto = salvar_foto(conteudo, extensao)
    # a lixeira só vale se for da mesma cooperativa de quem classificou
    if device_id is not None:
        lixeira = session.get(Dispositivo, device_id)
        if lixeira is None or lixeira.cooperativa_id != usuario.cooperativa_id:
            device_id = None

    session.add(
        Coleta(
            cooperativa_id=usuario.cooperativa_id,
            material=resultado.material,
            title=resultado.title,
            confidence=bolinhas,
            quality=resultado.quality,
            foto_path=foto,
            model_version=resultado.model_version,
            catador_id=usuario.login_id,
            device_id=device_id,
        )
    )
    session.commit()
    return deteccao
