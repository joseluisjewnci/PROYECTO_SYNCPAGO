from typing import List

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config.settings import ZONA_HORARIA  # MODIFICADO - ZONA HORARIA


def listar_eventos(db: Session, id_usuario: int, limite: int = 20) -> List[dict]:
    # Solo los eventos DE ESTE usuario, del más reciente al más antiguo
    limite = max(1, min(int(limite), 100))
    filas = db.execute(
        text(
            # MODIFICADO - ZONA HORARIA: la base guarda la fecha en su propia zona (UTC en Supabase) y sin zona;
            # aquí se convierte a la hora de ZONA_HORARIA para mostrarla correctamente.
            "SELECT tipo, exito, detalle, ip, "
            "(fecha AT TIME ZONE current_setting('TimeZone')) AT TIME ZONE :zona AS fecha "
            "FROM eventos_seguridad "
            "WHERE id_usuario = :id_usuario ORDER BY eventos_seguridad.fecha DESC, id_evento DESC LIMIT :limite;"
        ),
        {"id_usuario": id_usuario, "limite": limite, "zona": ZONA_HORARIA},
    ).fetchall()
    eventos = []
    for fila in filas:
        dato = dict(fila._mapping)
        fecha = dato["fecha"]
        dato["fecha"] = fecha.isoformat() if hasattr(fecha, "isoformat") else str(fecha)
        eventos.append(dato)
    return eventos

