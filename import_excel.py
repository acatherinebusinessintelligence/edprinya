"""
Importa los datos de Hoja1 del Excel a la base de datos SQLite.
Ejecutar UNA sola vez: python import_excel.py

Credenciales de estudiantes:
  - Usuario: correo del Excel
  - Contraseña: número de ID (ej. 000896432)
"""

import os
import openpyxl
from dotenv import load_dotenv
from app import app
from models import db, Usuario, Estudiante, Nota

load_dotenv()

EXCEL_PATH = os.path.join(
    os.path.expanduser("~"),
    "OneDrive", "Documentos", "Uniminuto",
    "Segundo corte", "Todas notas_Seguncorte .xlsx"
)

HOJA = "Hoja1"


def limpiar_float(valor):
    try:
        return float(valor) if valor is not None else 0.0
    except (ValueError, TypeError):
        return 0.0


def importar():
    with app.app_context():
        db.create_all()

        # Crear usuario admin si no existe
        admin_email = os.getenv("ADMIN_EMAIL", "profesor@uniminuto.edu.co")
        admin_password = os.getenv("ADMIN_PASSWORD", "admin123")

        if not Usuario.query.filter_by(email=admin_email).first():
            admin = Usuario(email=admin_email, rol="admin")
            admin.set_password(admin_password)
            db.session.add(admin)
            print(f"Admin creado: {admin_email}")

        # Leer Excel
        wb = openpyxl.load_workbook(EXCEL_PATH, data_only=True)
        ws = wb[HOJA]

        creados = 0
        omitidos = 0

        for row in ws.iter_rows(min_row=2, values_only=True):
            nombre = row[0]
            apellido = row[1]
            numero_id = str(row[2]).strip() if row[2] else None
            correo = str(row[3]).strip().lower() if row[3] else None
            grupo = str(row[4]).strip() if row[4] else None
            taller = limpiar_float(row[5])
            parcial = limpiar_float(row[6])
            quiz = limpiar_float(row[7])
            cuestionario = limpiar_float(row[8])

            if not correo or not numero_id or not nombre:
                omitidos += 1
                continue

            if Usuario.query.filter_by(email=correo).first():
                omitidos += 1
                continue

            usuario = Usuario(email=correo, rol="estudiante")
            usuario.set_password(str(int(numero_id)))
            db.session.add(usuario)
            db.session.flush()

            est = Estudiante(
                usuario_id=usuario.id,
                numero_id=numero_id,
                nombre=nombre,
                apellido=apellido,
                grupo=grupo,
            )
            db.session.add(est)
            db.session.flush()

            nota = Nota(
                estudiante_id=est.id,
                taller=taller,
                parcial=parcial,
                quiz=quiz,
                cuestionario=cuestionario,
            )
            db.session.add(nota)
            creados += 1

        db.session.commit()
        print(f"Importación completa: {creados} estudiantes creados, {omitidos} omitidos.")


if __name__ == "__main__":
    importar()
