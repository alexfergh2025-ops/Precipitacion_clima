import mysql.connector
from mysql.connector import pooling
from config import Config
import pandas as pd

cnxpool = pooling.MySQLConnectionPool(
    pool_name="clima_pool",
    pool_size=5,
    host=Config.MYSQL_HOST,
    user=Config.MYSQL_USER,
    password=Config.MYSQL_PASSWORD,
    database=Config.MYSQL_DB
)

def get_connection():
    return cnxpool.get_connection()

def register_user(nombre, correo, contrasena):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO usuarios (nombre_usuario, correo, contrasena) VALUES (%s, %s, %s)",
                       (nombre, correo, contrasena))
        conn.commit()
        return True
    except mysql.connector.IntegrityError:
        return False
    finally:
        cursor.close()
        conn.close()

def login_user(nombre, contrasena):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM usuarios WHERE nombre_usuario=%s AND contrasena=%s", (nombre, contrasena))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user is not None

def get_all_clima():
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM clima_huancayo_horario ORDER BY fecha, hora", conn)
    conn.close()
    df['fecha'] = pd.to_datetime(df['fecha']).dt.strftime('%Y-%m-%d')
    df['hora'] = pd.to_timedelta(df['hora']).apply(
        lambda td: f"{int(td.total_seconds() // 3600):02d}:{int((td.total_seconds() % 3600) // 60):02d}"
    )
    return df

def add_clima_records(records):
    if len(records) < 5:
        raise ValueError("Mínimo 5 registros")
    for rec in records:
        if len(rec) != 9 or not all(isinstance(x, (str, float, int)) for x in rec):
            raise ValueError("Formato inválido")
    conn = get_connection()
    cursor = conn.cursor()
    query = "INSERT INTO clima_huancayo_horario (fecha, hora, temperatura, temp_max_diaria, temp_min_diaria, prob_lluvia, precipitacion, viento, humedad) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"
    try:
        cursor.executemany(query, records)
        conn.commit()
        return cursor.rowcount
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()

def update_clima(record_id, **kwargs):
    if not kwargs:
        return False
    set_clause = ', '.join([f"{k}=%s" for k in kwargs.keys()])
    values = list(kwargs.values()) + [record_id]
    query = f"UPDATE clima_huancayo_horario SET {set_clause} WHERE id=%s"
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(query, values)
    conn.commit()
    affected = cursor.rowcount
    cursor.close()
    conn.close()
    return affected > 0

def delete_clima(record_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM clima_huancayo_horario WHERE id=%s", (record_id,))
    conn.commit()
    affected = cursor.rowcount
    cursor.close()
    conn.close()
    return affected > 0

def get_record_by_id(record_id):
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM clima_huancayo_horario WHERE id=%s", conn, params=(record_id,))
    conn.close()
    if df.empty:
        return None
    row = df.iloc[0]
    row['fecha'] = pd.to_datetime(row['fecha']).strftime('%Y-%m-%d')
    # Fix: Formateo scalar Timedelta (aplica lambda directamente, sin .apply para scalar)
    td = pd.to_timedelta(row['hora'])
    row['hora'] = f"{int(td.total_seconds() // 3600):02d}:{int((td.total_seconds() % 3600) // 60):02d}"
    return row

def get_last_24_records():
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM clima_huancayo_horario ORDER BY fecha DESC, hora DESC LIMIT 48", conn)
    if len(df) < 24:
        print(f"Advertencia: Solo {len(df)} registros; usando todos.")
    df = df.sort_values(['fecha', 'hora']).reset_index(drop=True).tail(24)
    conn.close()
    return df