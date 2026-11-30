from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.controllers.gasto_controller import gasto_es_del_usuario
from app.controllers.notificacion_controller import programar_sincronizacion_gasto
from app.controllers.recordatorio_controller import (
    actualizar_tiempo_antelacion,
    obtener_alertas_recordatorios,
    obtener_recordatorio_por_gasto,
    obtener_recordatorios_usuario,
)
from app.utils.auth import es_propietario, get_usuario_actual
from app.utils.response import response_error, response_error_servidor, response_success

router = APIRouter(
    prefix="/recordatorios",
    tags=["Recordatorios"], 
    dependencies=[Depends(get_usuario_actual)] 
)

@router.get("/alertas")
def listar_alertas(db: Session = Depends(get_db), usuario_actual: dict = Depends(get_usuario_actual)):
    try:
        alertas = obtener_alertas_recordatorios(db, usuario_actual["id_usuario"])
        return response_success(
            mensaje="Alertas de recordatorios obtenidas",
            data=alertas,
            code=200
        )
    except Exception as error:  # noqa: BLE001
        return response_error_servidor("Error al consultar las alertas", error)

# =========================================================
# TODOS LOS RECORDATORIOS DE UN USUARIO (una sola petición)
# =========================================================
@router.get("/usuario/{id_usuario}")
def listar_recordatorios_usuario(id_usuario: int, db: Session = Depends(get_db), usuario_actual: dict = Depends(get_usuario_actual)):
    try:
        if not es_propietario(usuario_actual, id_usuario):
            return response_error(mensaje="No tienes permiso para acceder a los datos de otro usuario", error="FORBIDDEN", code=403)
        recordatorios = obtener_recordatorios_usuario(db, id_usuario)
        return response_success(
            mensaje="Recordatorios del usuario obtenidos con éxito",
            data=recordatorios,
            code=200
        )
    except Exception as error:  # noqa: BLE001
        return response_error_servidor("Error al consultar los recordatorios del usuario", error)

@router.get("/gasto/{id_gasto}")
def consultar_recordatorio_gasto(id_gasto: int, db: Session = Depends(get_db), usuario_actual: dict = Depends(get_usuario_actual)):
    try:
        if not gasto_es_del_usuario(db, id_gasto, usuario_actual["id_usuario"]):
            return response_error(mensaje="Gasto no encontrado", error="GASTO_NOT_FOUND", code=404)
        recordatorio = obtener_recordatorio_por_gasto(db, id_gasto)
        if not recordatorio:
            return response_error(
                mensaje="Este gasto no tiene un recordatorio asociado",
                error="RECORDATORIO_NOT_FOUND",
                code=404
            )
        return response_success(
            mensaje="Recordatorio del gasto obtenido con éxito",
            data=recordatorio,
            code=200
        )
    except Exception as error:  # noqa: BLE001
        return response_error_servidor("Error al consultar el recordatorio del gasto", error)

@router.patch("/gasto/{id_gasto}")
def editar_tiempo_antelacion(
    id_gasto: int,
    tiempo_antelacion: int,
    db: Session = Depends(get_db),usuario_actual: dict = Depends(get_usuario_actual)
):
    try:
        if not gasto_es_del_usuario(db, id_gasto, usuario_actual["id_usuario"]):
            return response_error(mensaje="Gasto no encontrado", error="GASTO_NOT_FOUND", code=404)
        if tiempo_antelacion <= 0:
            return response_error(
                mensaje="El tiempo de antelación debe ser mayor a 0 minutos",
                error="TIEMPO_ANTELACION_INVALIDO",
                code=422
            )
        actualizado = actualizar_tiempo_antelacion(db, id_gasto, tiempo_antelacion)
        if actualizado:
            programar_sincronizacion_gasto(id_gasto)  # el aviso del evento cambia con la antelación
        if not actualizado:
            return response_error(
                mensaje="Este gasto no tiene un recordatorio asociado",
                error="RECORDATORIO_NOT_FOUND",
                code=404
            )
        return response_success(
            mensaje="Tiempo de antelación actualizado con éxito",
            data=actualizado,
            code=200
        )
    except Exception as error:  # noqa: BLE001
        return response_error_servidor("Error al actualizar el tiempo de antelación", error)
