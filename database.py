import sqlite3
from pathlib import Path

DB_NAME = Path(__file__).with_name('turismo_vip.db')

def conectar():
    conn = sqlite3.connect(DB_NAME, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    conn.execute('PRAGMA busy_timeout = 20000')
    return conn

def _columnas(conn, tabla):
    return {r['name'] for r in conn.execute(f'PRAGMA table_info({tabla})').fetchall()}

def inicializar_db():
    with conectar() as conn:
        conn.executescript('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            nombre TEXT NOT NULL,
            rol TEXT NOT NULL CHECK(rol IN ('admin','delegado')),
            ruta TEXT,
            activo INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS vehiculos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            placa TEXT UNIQUE NOT NULL,
            marca TEXT NOT NULL,
            modelo TEXT NOT NULL,
            color TEXT NOT NULL,
            capacidad INTEGER NOT NULL CHECK(capacidad IN (4,6)),
            activo INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS conductores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            documento TEXT,
            telefono TEXT,
            vehiculo_id INTEGER NOT NULL,
            activo INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY(vehiculo_id) REFERENCES vehiculos(id)
        );
        CREATE TABLE IF NOT EXISTS salidas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT NOT NULL,
            hora TEXT NOT NULL,
            ruta TEXT NOT NULL,
            conductor_id INTEGER NOT NULL,
            vehiculo_id INTEGER NOT NULL,
            creado_por INTEGER,
            creado_en TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(conductor_id) REFERENCES conductores(id),
            FOREIGN KEY(vehiculo_id) REFERENCES vehiculos(id),
            FOREIGN KEY(creado_por) REFERENCES usuarios(id)
        );
        CREATE TABLE IF NOT EXISTS asientos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            salida_id INTEGER NOT NULL,
            numero INTEGER NOT NULL,
            estado TEXT NOT NULL DEFAULT 'Disponible' CHECK(estado IN ('Disponible','Reservado','Vendido','Bloqueado')),
            pasajero TEXT,
            telefono TEXT,
            UNIQUE(salida_id, numero),
            FOREIGN KEY(salida_id) REFERENCES salidas(id) ON DELETE CASCADE
        );
        ''')
        # Migraciones aditivas: no borran ni recrean datos existentes.
        if 'grupo' not in _columnas(conn, 'usuarios'):
            conn.execute('ALTER TABLE usuarios ADD COLUMN grupo TEXT')
        if 'grupo' not in _columnas(conn, 'vehiculos'):
            conn.execute('ALTER TABLE vehiculos ADD COLUMN grupo TEXT')
        conn.execute("CREATE TABLE IF NOT EXISTS movimientos_asientos (id INTEGER PRIMARY KEY AUTOINCREMENT, asiento_id INTEGER NOT NULL, usuario_id INTEGER, estado_anterior TEXT, estado_nuevo TEXT NOT NULL, pasajero TEXT, telefono TEXT, creado_en TEXT DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(asiento_id) REFERENCES asientos(id) ON DELETE CASCADE, FOREIGN KEY(usuario_id) REFERENCES usuarios(id))")

def consulta(sql, params=()):
    with conectar() as conn:
        return conn.execute(sql, params).fetchall()

def ejecutar(sql, params=()):
    with conectar() as conn:
        cur = conn.execute(sql, params)
        return cur.lastrowid
