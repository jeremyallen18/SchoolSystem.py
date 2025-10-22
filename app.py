from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file
from config import get_connection
import io
import barcode
from barcode.writer import ImageWriter
import qrcode
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'tu_clave_secreta_aqui'  # 🔒 Clave secreta para sesiones


# ------------------ INICIO ------------------
@app.route('/')
def index():
    return render_template('login.html')


# ------------------ ALUMNOS ------------------
@app.route('/alumnos')
def alumnos():
    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT * FROM alumnos")
        data = cursor.fetchall()
    conn.close()
    return render_template('alumnos.html', alumnos=data)

@app.route('/alumnos/agregar', methods=['POST'])
def agregar_alumno():
    nombre = request.form['nombre']
    carrera = request.form['carrera']
    matricula = request.form['matricula']
    correo = request.form['correo']

    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute(
            "INSERT INTO alumnos (nombre, carrera, matricula, correo) VALUES (%s, %s, %s, %s)",
            (nombre, carrera, matricula, correo)
        )
        conn.commit()
    conn.close()
    return redirect(url_for('alumnos'))

@app.route('/alumnos/editar', methods=['POST'])
def editar_alumno():
    id = request.form['id']
    nombre = request.form['nombre']
    carrera = request.form['carrera']
    matricula = request.form['matricula']
    correo = request.form['correo']

    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute(
            "UPDATE alumnos SET nombre = %s, carrera = %s, matricula = %s, correo = %s WHERE id = %s",
            (nombre, carrera, matricula, correo, id)
        )
        conn.commit()
    conn.close()
    return redirect(url_for('alumnos'))

@app.route('/alumnos/eliminar/<int:id>', methods=['DELETE'])
def eliminar_alumno(id):
    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("DELETE FROM alumnos WHERE id = %s", (id,))
        conn.commit()
    conn.close()
    return '', 200


# ------------------ PROFESORES ------------------
@app.route('/profesores')
def profesores():
    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT * FROM profesores")
        data = cursor.fetchall()
    conn.close()
    return render_template('profesores.html', profesores=data)

@app.route('/profesores/agregar', methods=['POST'])
def agregar_profesor():
    nombre = request.form['nombre']
    especialidad = request.form['especialidad']
    cct = request.form['cct']

    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute(
            "INSERT INTO profesores (nombre, especialidad, cct) VALUES (%s, %s, %s)",
            (nombre, especialidad, cct)
        )
        conn.commit()
    conn.close()
    return redirect(url_for('profesores'))


# ------------------ MATERIAS ------------------
@app.route('/materias')
def materias():
    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT * FROM materias")
        data = cursor.fetchall()
    conn.close()
    return render_template('materias.html', materias=data)

@app.route('/materias/agregar', methods=['POST'])
def agregar_materia():
    nombre = request.form['nombre']
    clave = request.form['clave']
    semestre = request.form.get('semestre')
    materia_previa_id = request.form.get('seriacion')

    if materia_previa_id == "":
        materia_previa_id = None

    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("""
            INSERT INTO materias (nombre, clave, semestre, materia_previa_id)
            VALUES (%s, %s, %s, %s)
        """, (nombre, clave, semestre, materia_previa_id))
        conn.commit()
    conn.close()
    return redirect(url_for('materias'))


# ------------------ HORARIOS ------------------
@app.route('/horarios')
def horarios():
    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT h.id, m.nombre AS materia, p.nombre AS profesor, h.dia_semana, h.hora_inicio, h.hora_fin
            FROM horarios h
            JOIN materias m ON h.materia_id = m.id
            JOIN profesores p ON h.profesor_id = p.id
        """)
        data = cursor.fetchall()
        
        for h in data:
            h['hora_inicio_str'] = h['hora_inicio'].strftime("%H:%M") if hasattr(h['hora_inicio'], 'strftime') else h['hora_inicio']
            h['hora_fin_str'] = h['hora_fin'].strftime("%H:%M") if hasattr(h['hora_fin'], 'strftime') else h['hora_fin']
        
        cursor.execute("SELECT * FROM materias")
        materias = cursor.fetchall()
        cursor.execute("SELECT * FROM profesores")
        profesores = cursor.fetchall()
    conn.close()
    return render_template('horarios.html', horarios=data, materias=materias, profesores=profesores)


# ------------------ LOGIN ------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        tipo = request.form['tipo']
        identificador = request.form['identificador']
        password = request.form.get('password', '')

        conn = get_connection()
        with conn.cursor() as cursor:
            if tipo == 'alumno':
                cursor.execute("SELECT * FROM alumnos WHERE matricula=%s", (identificador,))
                user = cursor.fetchone()
                if user:
                    session['user'] = user['nombre']
                    session['tipo'] = 'alumno'
                    session['id'] = user['id']
                    return redirect(url_for('dashboard_alumno'))
                else:
                    flash('Matrícula incorrecta')

            elif tipo == 'profesor':
                cursor.execute("SELECT * FROM profesores WHERE cct=%s", (identificador,))
                user = cursor.fetchone()
                if user:
                    session['user'] = user['nombre']
                    session['tipo'] = 'profesor'
                    session['id'] = user['id']
                    return redirect(url_for('dashboard_profesor'))
                else:
                    flash('CCT incorrecto')

            elif tipo == 'admin':
                cursor.execute("SELECT * FROM administradores WHERE usuario=%s AND password=%s", 
                               (identificador, password))
                admin = cursor.fetchone()
                if admin:
                    session['user'] = admin['nombre']
                    session['tipo'] = 'admin'
                    session['id'] = admin['id']
                    return redirect(url_for('dashboard_admin'))
                else:
                    flash('Credenciales de administrador incorrectas')

        conn.close()
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# ------------------ DASHBOARD ALUMNO ------------------
@app.route('/dashboard/alumno')
def dashboard_alumno():
    if 'tipo' not in session or session['tipo'] != 'alumno':
        return redirect(url_for('login'))

    alumno_id = session.get('id')
    conn = get_connection()
    
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT r.id, m.nombre AS materia, r.periodo, r.activo, r.semestre, r.fecha,
                   m.semestre as materia_semestre
            FROM reinscripciones r
            JOIN materias m ON r.materia_id = m.id
            WHERE r.alumno_id=%s
        """, (alumno_id,))
        reinscripciones = cursor.fetchall()

        cursor.execute("SELECT * FROM alumnos WHERE id=%s", (alumno_id,))
        datos_estudiante = cursor.fetchone() or {}

        cursor.execute("SELECT estado, tipo_semestre FROM config_reinscripciones WHERE id=1")
        config_reinscripciones = cursor.fetchone()
        
        if not config_reinscripciones:
            config_reinscripciones = {'estado': False, 'tipo_semestre': 'todos'}
        
        if config_reinscripciones['estado']:
            if config_reinscripciones['tipo_semestre'] == 'pares':
                cursor.execute("SELECT * FROM materias WHERE semestre IN (2, 4, 6, 8)")
            elif config_reinscripciones['tipo_semestre'] == 'impares':
                cursor.execute("SELECT * FROM materias WHERE semestre IN (1, 3, 5, 7, 9)")
            else:
                cursor.execute("SELECT * FROM materias")
            materias_disponibles = cursor.fetchall()
        else:
            materias_disponibles = []

        if config_reinscripciones['estado']:
            if config_reinscripciones['tipo_semestre'] == 'pares':
                semestres_disponibles = [2, 4, 6, 8]
            elif config_reinscripciones['tipo_semestre'] == 'impares':
                semestres_disponibles = [1, 3, 5, 7, 9]
            else:
                semestres_disponibles = [1, 2, 3, 4, 5, 6, 7, 8, 9]
        else:
            semestres_disponibles = []

    conn.close()

    datos_estudiante = {
        "nombre": datos_estudiante.get("nombre", "Alumno"),
        "matricula": datos_estudiante.get("matricula", "N/A"),
        "carrera": datos_estudiante.get("carrera", "Carrera no especificada"),
        "correo": datos_estudiante.get("correo", "N/A"),
        "semestre": datos_estudiante.get("semestre_actual", "1"),
        "estatus": "Activo",
        "vigencia_credencial": "Dic 2025",
        "fecha_emision": "01/01/2025"
    }

    año_actual = datetime.now().year
    mes_actual = datetime.now().month
    periodo = f"{año_actual}-{'1' if mes_actual <= 6 else '2'}"

    return render_template(
        'dashboard_alumno.html',
        user=session.get('user', 'Alumno'),
        mis_reinscripciones=reinscripciones,
        datos_estudiante=datos_estudiante,
        reinscripciones_activas=config_reinscripciones['estado'],
        config_reinscripciones=config_reinscripciones,
        materias_disponibles=materias_disponibles,
        semestres_disponibles=semestres_disponibles,
        periodo_actual=periodo,
        active_tab='reinscripcion'
    )

@app.route('/alumno/agregar_reinscripcion', methods=['POST'])
def agregar_reinscripcion_alumno():
    if 'tipo' not in session or session['tipo'] != 'alumno':
        return redirect(url_for('login'))
    
    alumno_id = session.get('id')
    materia_id = request.form.get('materia_id')
    periodo = request.form.get('periodo')
    semestre = request.form.get('semestre')
    
    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT estado, tipo_semestre FROM config_reinscripciones WHERE id=1")
        config = cursor.fetchone()
        
        if not config or not config['estado']:
            flash('Las reinscripciones no están activas en este momento', 'error')
            return redirect(url_for('dashboard_alumno'))
        
        if config['tipo_semestre'] == 'pares' and int(semestre) % 2 != 0:
            flash('Solo se permiten reinscripciones para semestres pares', 'error')
            return redirect(url_for('dashboard_alumno'))
        elif config['tipo_semestre'] == 'impares' and int(semestre) % 2 == 0:
            flash('Solo se permiten reinscripciones para semestres impares', 'error')
            return redirect(url_for('dashboard_alumno'))
        
        cursor.execute("""
            SELECT id FROM reinscripciones 
            WHERE alumno_id=%s AND materia_id=%s AND periodo=%s
        """, (alumno_id, materia_id, periodo))
        
        if cursor.fetchone():
            flash('Ya tienes esta materia reinscrita para este período', 'warning')
            return redirect(url_for('dashboard_alumno'))
        
        cursor.execute("""
            INSERT INTO reinscripciones (alumno_id, materia_id, periodo, semestre, fecha, activo)
            VALUES (%s, %s, %s, %s, NOW(), TRUE)
        """, (alumno_id, materia_id, periodo, semestre))
        conn.commit()
    
    conn.close()
    flash('Reinscripción realizada exitosamente', 'success')
    return redirect(url_for('dashboard_alumno'))


# ------------------ DASHBOARD PROFESOR ------------------
@app.route('/dashboard/profesor')
def dashboard_profesor():
    if 'tipo' not in session or session['tipo'] != 'profesor':
        return redirect(url_for('login'))

    profesor_id = session.get('id')
    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT h.id, m.nombre AS materia, h.dia_semana, h.hora_inicio, h.hora_fin
            FROM horarios h
            JOIN materias m ON h.materia_id = m.id
            WHERE h.profesor_id=%s
        """, (profesor_id,))
        horarios = cursor.fetchall()
    conn.close()
    return render_template('dashboard_profesor.html', user=session['user'], horarios=horarios)


# ------------------ DASHBOARD ADMIN ------------------
@app.route('/dashboard/admin')
def dashboard_admin():
    if 'tipo' not in session or session['tipo'] != 'admin':
        flash('Acceso restringido a administradores')
        return redirect(url_for('login'))

    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) AS total_alumnos FROM alumnos")
        total_alumnos = cursor.fetchone()['total_alumnos']

        cursor.execute("SELECT COUNT(*) AS total_profesores FROM profesores")
        total_profesores = cursor.fetchone()['total_profesores']

        cursor.execute("SELECT COUNT(*) AS total_materias FROM materias")
        total_materias = cursor.fetchone()['total_materias']

        cursor.execute("SELECT estado FROM config_reinscripciones WHERE id=1")
        reinscripciones_activas = cursor.fetchone()['estado']

    conn.close()

    return render_template(
        'dashboard_admin.html',
        user=session['user'],
        total_alumnos=total_alumnos,
        total_profesores=total_profesores,
        total_materias=total_materias,
        reinscripciones_activas=reinscripciones_activas
    )


# ------------------ ACTUALIZAR DATOS ALUMNO ------------------
@app.route('/alumno/actualizar_datos', methods=['POST'])
def actualizar_datos():
    nombre = request.form.get('nombre')
    correo = request.form.get('correo')
    carrera = request.form.get('carrera')
    matricula = request.form.get('matricula')

    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("""
            UPDATE alumnos
            SET nombre=%s, correo=%s, carrera=%s
            WHERE matricula=%s
        """, (nombre, correo, carrera, matricula))
        conn.commit()

    flash("Datos actualizados correctamente.", "success")
    return redirect(url_for('dashboard_alumno'))


# ------------------ PANEL ADMIN REINSCRIPCIONES ------------------
@app.route('/admin/reinscripciones', methods=['GET', 'POST'])
def admin_reinscripciones():
    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT estado, tipo_semestre FROM config_reinscripciones WHERE id = 1")
        config = cursor.fetchone()
    
    if not config:
        with conn.cursor() as cursor:
            cursor.execute("INSERT INTO config_reinscripciones (id, estado, tipo_semestre) VALUES (1, 0, 'todos')")
            conn.commit()
        estado = False
        tipo_semestre = 'todos'
    else:
        estado = config['estado']
        tipo_semestre = config['tipo_semestre']
    
    if request.method == 'POST':
        estado = request.form.get('estado') == '1'
        tipo_semestre = request.form.get('tipo_semestre', 'todos')
        
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE config_reinscripciones SET estado = %s, tipo_semestre = %s WHERE id = 1",
                (estado, tipo_semestre)
            )
            conn.commit()
    
    conn.close()
    return render_template('reinscripciones_admin.html', estado=estado, tipo_semestre=tipo_semestre)

# ------------------ GENERAR CÓDIGOS ------------------
@app.route('/codigo_barras/<matricula>')
def generar_codigo_barras(matricula):
    # Genera un código de barras (Code128) y lo devuelve como PNG en memoria
    EAN = barcode.get('code128', str(matricula), writer=ImageWriter())
    buffer = io.BytesIO()
    EAN.write(buffer)
    buffer.seek(0)
    return send_file(buffer, mimetype='image/png')

@app.route('/qr/<matricula>/<nombre>')
def generar_qr(matricula, nombre):
    # Genera un QR con "matricula|nombre" y lo devuelve como PNG en memoria
    qr_data = f"{matricula}|{nombre}"
    qr_img = qrcode.make(qr_data)
    buffer = io.BytesIO()
    qr_img.save(buffer, format='PNG')
    buffer.seek(0)
    return send_file(buffer, mimetype='image/png')


# ------------------ MAIN ------------------
if __name__ == '__main__':
    app.run(debug=True)
