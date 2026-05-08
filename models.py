from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    rol = db.Column(db.String(20), nullable=False)  # 'estudiante' o 'admin'
    estudiante = db.relationship("Estudiante", backref="usuario", uselist=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Estudiante(db.Model):
    __tablename__ = "estudiantes"
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    numero_id = db.Column(db.String(20), unique=True, nullable=False)
    nombre = db.Column(db.String(100), nullable=False)
    apellido = db.Column(db.String(100), nullable=False)
    grupo = db.Column(db.String(50))
    notas = db.relationship("Nota", backref="estudiante", uselist=False)


class Nota(db.Model):
    __tablename__ = "notas"
    id = db.Column(db.Integer, primary_key=True)
    estudiante_id = db.Column(db.Integer, db.ForeignKey("estudiantes.id"), nullable=False)
    taller = db.Column(db.Float, default=0.0)
    parcial = db.Column(db.Float, default=0.0)
    quiz = db.Column(db.Float, default=0.0)
    cuestionario = db.Column(db.Float, default=0.0)
    observacion = db.Column(db.Text, nullable=True)

    @property
    def total(self):
        return round(
            (self.taller or 0) * 0.25
            + (self.parcial or 0) * 0.40
            + (self.quiz or 0) * 0.25
            + (self.cuestionario or 0) * 0.10,
            2,
        )

    @property
    def estado(self):
        return "Aprobado" if self.total >= 30 else "Reprobado"


class Mensaje(db.Model):
    __tablename__ = "mensajes"
    id = db.Column(db.Integer, primary_key=True)
    estudiante_id = db.Column(db.Integer, db.ForeignKey("estudiantes.id"), nullable=False)
    texto = db.Column(db.Text, nullable=False)
    link = db.Column(db.String(500), nullable=True)
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
    respuesta = db.Column(db.Text, nullable=True)
    fecha_respuesta = db.Column(db.DateTime, nullable=True)
    estudiante = db.relationship("Estudiante", backref="mensajes")
