from fastapi.responses import FileResponse
import os
import sqlite3
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = os.getenv('DB_PATH', './app.db')
PORT = int(os.getenv('PORT', 8001))

class Cliente(BaseModel):
    nombre_cliente: str
    necesidad: str
    servicios_requeridos: list
    presupuesto: int
    ubicacion: str

class Waitlist(BaseModel):
    email: str

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS clientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_cliente TEXT,
            necesidad TEXT,
            servicios_requeridos TEXT,
            presupuesto INTEGER,
            ubicacion TEXT
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS waitlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    seed_data = [
        {"nombre_cliente": "Tech Innovators Inc.", "necesidad": "Desarrollo de software a medida", "servicios_requeridos": ["Desarrollo web", "Integración de API"], "presupuesto": 15000, "ubicacion": "San Francisco, CA"},
        {"nombre_cliente": "Green Thumb Landscaping", "necesidad": "Marketing digital", "servicios_requeridos": ["SEO", "Gestión de redes sociales"], "presupuesto": 5000, "ubicacion": "Austin, TX"},
        {"nombre_cliente": "Healthy Bites Cafe", "necesidad": "Diseño de menú y branding", "servicios_requeridos": ["Diseño gráfico", "Consultoría de marca"], "presupuesto": 3000, "ubicacion": "New York, NY"},
        {"nombre_cliente": "FitLife Gym", "necesidad": "Desarrollo de aplicación móvil", "servicios_requeridos": ["Desarrollo de app", "UX/UI Design"], "presupuesto": 20000, "ubicacion": "Los Angeles, CA"},
        {"nombre_cliente": "EcoHome Solutions", "necesidad": "Estrategia de contenido", "servicios_requeridos": ["Redacción de blogs", "Gestión de contenido"], "presupuesto": 4000, "ubicacion": "Seattle, WA"},
    ]
    for cliente in seed_data:
        cursor.execute('''
            INSERT INTO clientes (nombre_cliente, necesidad, servicios_requeridos, presupuesto, ubicacion)
            VALUES (?, ?, ?, ?, ?)
        ''', (cliente['nombre_cliente'], cliente['necesidad'], ', '.join(cliente['servicios_requeridos']), cliente['presupuesto'], cliente['ubicacion']))
    conn.commit()
    conn.close()

@app.on_event("startup")
def startup_event():
    init_db()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/waitlist")
def add_to_waitlist(waitlist: Waitlist):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('INSERT INTO waitlist (email) VALUES (?)', (waitlist.email,))
    conn.commit()
    total = cursor.lastrowid
    conn.close()
    return {"ok": True, "total": total}

@app.get("/waitlist/count")
def waitlist_count():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) as count FROM waitlist')
    count = cursor.fetchone()['count']
    conn.close()
    return {"count": count}

@app.get("/clientes")
def get_clientes():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM clientes')
    clientes = cursor.fetchall()
    conn.close()
    return [dict(cliente) for cliente in clientes]

@app.post("/clientes")
def create_cliente(cliente: Cliente):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO clientes (nombre_cliente, necesidad, servicios_requeridos, presupuesto, ubicacion)
        VALUES (?, ?, ?, ?, ?)
    ''', (cliente.nombre_cliente, cliente.necesidad, ', '.join(cliente.servicios_requeridos), cliente.presupuesto, cliente.ubicacion))
    conn.commit()
    conn.close()
    return {"ok": True}

@app.get("/clientes/{cliente_id}")
def get_cliente(cliente_id: int):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM clientes WHERE id = ?', (cliente_id,))
    cliente = cursor.fetchone()
    conn.close()
    if cliente is None:
        raise HTTPException(status_code=404, detail="Cliente not found")
    return dict(cliente)

@app.put("/clientes/{cliente_id}")
def update_cliente(cliente_id: int, cliente: Cliente):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE clientes SET nombre_cliente = ?, necesidad = ?, servicios_requeridos = ?, presupuesto = ?, ubicacion = ?
        WHERE id = ?
    ''', (cliente.nombre_cliente, cliente.necesidad, ', '.join(cliente.servicios_requeridos), cliente.presupuesto, cliente.ubicacion, cliente_id))
    conn.commit()
    conn.close()
    return {"ok": True}

@app.delete("/clientes/{cliente_id}")
def delete_cliente(cliente_id: int):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('DELETE FROM clientes WHERE id = ?', (cliente_id,))
    conn.commit()
    conn.close()
    return {"ok": True}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)

@app.get("/", include_in_schema=False)
@app.get("/{_spa_path:path}", include_in_schema=False)
async def _serve_spa(_spa_path: str = ""):
    import os as _os
    _idx = _os.path.join(_os.path.dirname(__file__), "..", "frontend", "index.html")
    if not _os.path.exists(_idx):
        _idx = "frontend/index.html"
    if _os.path.exists(_idx):
        return FileResponse(_idx, media_type="text/html")
    from fastapi.responses import JSONResponse
    return JSONResponse({"error": "frontend not found"}, status_code=404)
