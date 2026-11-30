from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config.settings import ZONA_HORARIA  # MODIFICADO - ZONA HORARIA


def obtener_historial_gasto(db: Session, id_gasto: int):
    sql = text("""
        SELECT t.estado AS estado_registrado, 
               TO_CHAR((t.fecha_registro AT TIME ZONE current_setting('TimeZone')) AT TIME ZONE :zona, 'YYYY-MM-DD HH24:MI:SS') AS fecha_cambio -- MODIFICADO - ZONA HORARIA
        FROM trazabilidad t 
        WHERE t.id_gasto = :id_gasto 
        ORDER BY t.fecha_registro DESC;
    """)
    resultado = db.execute(sql, {"id_gasto": id_gasto, "zona": ZONA_HORARIA})
    return [dict(row._mapping) for row in resultado]
