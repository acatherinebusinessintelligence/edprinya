import os
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from dotenv import load_dotenv
from models import db, Usuario, Estudiante, Nota, Mensaje
from datetime import datetime

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "cambia-esto")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///notas.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Debes iniciar sesión para acceder."
login_manager.login_message_category = "warning"


@login_manager.user_loader
def load_user(user_id):
    return Usuario.query.get(int(user_id))


@app.route("/")
def index():
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()
        usuario = Usuario.query.filter_by(email=email).first()

        if usuario and usuario.check_password(password):
            login_user(usuario)
            return redirect(url_for("dashboard"))

        flash("Correo o contraseña incorrectos.", "danger")

    return render_template("login.html")


@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.rol == "admin":
        return redirect(url_for("admin"))
    return redirect(url_for("estudiante"))


@app.route("/estudiante")
@login_required
def estudiante():
    if current_user.rol != "estudiante":
        return redirect(url_for("admin"))
    est = current_user.estudiante
    nota = est.notas if est else None
    return render_template("dashboard_estudiante.html", estudiante=est, nota=nota)


@app.route("/admin")
@login_required
def admin():
    if current_user.rol != "admin":
        return redirect(url_for("estudiante"))

    busqueda = request.args.get("q", "").strip()
    grupo_filtro = request.args.get("grupo", "").strip()

    query = Estudiante.query

    if busqueda:
        like = f"%{busqueda}%"
        query = query.filter(
            (Estudiante.nombre.ilike(like)) |
            (Estudiante.apellido.ilike(like)) |
            (Estudiante.numero_id.ilike(like))
        )

    if grupo_filtro:
        query = query.filter_by(grupo=grupo_filtro)

    estudiantes = query.order_by(Estudiante.apellido).all()
    grupos = db.session.query(Estudiante.grupo).distinct().order_by(Estudiante.grupo).all()
    grupos = [g[0] for g in grupos if g[0]]

    mensajes_pendientes = Mensaje.query.filter_by(respuesta=None).count()

    return render_template(
        "dashboard_admin.html",
        estudiantes=estudiantes,
        grupos=grupos,
        busqueda=busqueda,
        grupo_filtro=grupo_filtro,
        mensajes_pendientes=mensajes_pendientes,
    )


@app.route("/estudiante/mensaje", methods=["POST"])
@login_required
def enviar_mensaje():
    if current_user.rol != "estudiante":
        return redirect(url_for("admin"))
    est = current_user.estudiante
    texto = request.form.get("texto", "").strip()
    link = request.form.get("link", "").strip() or None
    if texto:
        msg = Mensaje(estudiante_id=est.id, texto=texto, link=link)
        db.session.add(msg)
        db.session.commit()
        flash("Tu mensaje fue enviado al docente.", "success")
    else:
        flash("Escribe tu duda antes de enviar.", "warning")
    return redirect(url_for("estudiante"))


@app.route("/admin/mensajes")
@login_required
def mensajes_admin():
    if current_user.rol != "admin":
        return redirect(url_for("estudiante"))
    sin_respuesta = Mensaje.query.filter_by(respuesta=None).order_by(Mensaje.fecha.desc()).all()
    respondidos = Mensaje.query.filter(Mensaje.respuesta != None).order_by(Mensaje.fecha_respuesta.desc()).all()
    return render_template("mensajes_admin.html", sin_respuesta=sin_respuesta, respondidos=respondidos)


@app.route("/admin/mensajes/<int:mensaje_id>/responder", methods=["POST"])
@login_required
def responder_mensaje(mensaje_id):
    if current_user.rol != "admin":
        return redirect(url_for("estudiante"))
    msg = Mensaje.query.get_or_404(mensaje_id)
    respuesta = request.form.get("respuesta", "").strip()
    if respuesta:
        msg.respuesta = respuesta
        msg.fecha_respuesta = datetime.utcnow()
        db.session.commit()
        flash("Respuesta enviada al estudiante.", "success")
    return redirect(url_for("mensajes_admin"))


@app.route("/admin/editar/<int:estudiante_id>", methods=["GET", "POST"])
@login_required
def editar_notas(estudiante_id):
    if current_user.rol != "admin":
        return redirect(url_for("estudiante"))

    est = Estudiante.query.get_or_404(estudiante_id)
    nota = est.notas

    if request.method == "POST":
        nota.taller = float(request.form.get("taller") or 0)
        nota.parcial = float(request.form.get("parcial") or 0)
        nota.quiz = float(request.form.get("quiz") or 0)
        nota.cuestionario = float(request.form.get("cuestionario") or 0)
        nota.observacion = request.form.get("observacion", "").strip() or None
        db.session.commit()
        flash(f"Notas de {est.nombre} {est.apellido} actualizadas.", "success")
        return redirect(url_for("admin"))

    return render_template("editar_notas.html", estudiante=est, nota=nota)


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Sesión cerrada.", "info")
    return redirect(url_for("login"))


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
