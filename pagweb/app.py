# app.py inicio flask y sqlite
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
import os
from datetime import datetime, timedelta
from sqlalchemy import func, select

#importamos a json para envio de datos
import json



app = Flask(__name__)

app.config['SECRET_KEY'] = 'me_gustan_las_chips' 
# Configuración de la base de datos sqlite
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inundaciones.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

#Método de cálculo para su ec:
def calcular_regresion_lineal(x_valores, y_valores):
    n = len(x_valores)
    if n == 0:
        return 0, 0, "No hay datos suficientes"
    
    sum_x = sum(x_valores)
    sum_y = sum(y_valores)
    sum_xy = sum(x * y for x, y in zip(x_valores, y_valores))
    sum_x2 = sum(x**2 for x in x_valores)
    
    # Denominador para evitar división por cero
    denominador = (n * sum_x2 - sum_x**2)
    
    if denominador == 0:
        return 0, 0, "Datos insuficientes o constantes"

    # Fórmulas de m (pendiente) y b (intersección)
    m = (n * sum_xy - sum_x * sum_y) / denominador
    b = (sum_y - m * sum_x) / n
    
    # Formatear la ecuación como string
    signo = "+" if b >= 0 else "-"
    ecuacion_texto = f"y = {m:.2f}x {signo} {abs(b):.2f}"
    
    return m, b, ecuacion_texto



# secciones de la base de datos
class Buzon(db.Model):
    #estructura de buzon con formulario
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    subject = db.Column(db.String(150), nullable=True)
    message = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=db.func.current_timestamp())

class Alerta(db.Model):
    #registro de alerta de inundación
    id = db.Column(db.Integer, primary_key=True)
    location = db.Column(db.String(200), nullable=True)
    details = db.Column(db.Text, nullable=True)
    timestamp = db.Column(db.DateTime, default=db.func.current_timestamp())

def verificar_tendencia_inundacion(umbral=3, horas=2):
    """
    Verifica si hay un número de quejas (Buzon) 
    mayor al umbral en las últimas horas.
    """
    tiempo_limite = datetime.now() - timedelta(hours=horas)
    
    conteo = db.session.scalar(
        select(func.count(Buzon.id))
        .where(Buzon.timestamp >= tiempo_limite)
    )

    if conteo >= umbral:
        return True, conteo
    else:
        return False, conteo
def create_db():
    try:
        db.create_all()
    except Exception as e:
        print(f"Error al crear la base de datos: {e}")


# rutas de la aplicación
@app.route('/')
def home():
    """Ruta de la Portada/Home."""
    # DETECCIÓN DE TENDENCIA
    umbral = 5
    horas = 3
    alerta_activa, conteo_quejas = verificar_tendencia_inundacion(umbral=umbral, horas=horas)
    
    # verificar la alerta
    if alerta_activa:
        alerta_existente_reciente = db.session.scalar(
            select(Alerta)
            .where(Alerta.timestamp >= datetime.now() - timedelta(minutes=30))
            .order_by(Alerta.timestamp.desc())
        )

        if not alerta_existente_reciente:
            nueva_alerta = Alerta(
                location='Zona de Tendencia Alta AUTOMÁTICA',
                details=f'Alerta: Se detectaron {conteo_quejas} quejas en las últimas {horas} horas.'
            )
            db.session.add(nueva_alerta)
            db.session.commit()
            flash("¡Alerta Automática Activada por Quejas Altas!", 'error')
    

    alerta_reciente = db.session.scalar(
        select(Alerta).order_by(Alerta.timestamp.desc())
    )
    

    hay_alerta_inundacion = False
    if alerta_reciente and alerta_reciente.timestamp > datetime.now() - timedelta(hours=4):
        hay_alerta_inundacion = True
        
    
    return render_template('home.html', 
                            title='Inicio',
                            hay_alerta=hay_alerta_inundacion)



@app.route('/buzon', methods=['GET', 'POST'])
def buzon():
    """Ruta para el Buzón (Formulario de contacto)."""
    if request.method == 'POST':
        try:
            name = request.form['name']
            email = request.form['email']
            subject = request.form['subject']
            message = request.form['message']
            

            new_message = Buzon(name=name, email=email, subject=subject, message=message)
            db.session.add(new_message)
            db.session.commit()
            
            flash('¡Gracias! Tu mensaje ha sido enviado y será revisado.', 'success')#verificar porque no sale este mensaje
            return redirect(url_for('buzon'))
        except Exception as e:
            db.session.rollback()
            flash(f'Ocurrió un error al enviar el mensaje: {e}', 'error')
            return redirect(url_for('buzon'))
            
    return render_template('buzon.html', title='Buzón')

@app.route('/alerta', methods=['POST'])
def send_alert():
    """alerta de inundación."""
    try:
        location = request.form.get('location', 'reporte en home.')
        details = "Alerta desde la portada de la web."
        
        # Guarda registro de la alerta en la base de datos
        new_alert = Alerta(location=location, details=details)
        db.session.add(new_alert)
        db.session.commit()
        
        flash('¡Alerta de inundación registrada!.', 'error')#pendiente???
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error al registrar la alerta: {e}', 'error')
        
    
    return redirect(url_for('home'))

#calculadora de riesgo

@app.route('/riesgo')
def calculadora_riesgo():
    """Ruta la calculadora  de riesgo rapido."""
    return render_template('riesgo.html', title='Diagnóstico de Riesgo')

@app.route('/diagnostico', methods=['POST'])
def procesar_diagnostico():
    riesgo_score = 0
    
    p1 = request.form.get('p1_nivel') 
    p2 = request.form.get('p2_historial') 
    p3 = request.form.get('p3_mantenimiento') 
    
    
    if p1 == 'alto':
        riesgo_score += 2
    
    if p2 == 'alto':
        riesgo_score += 1 
        
    if p3 == 'alto':
        riesgo_score += 1 
        
    
    if riesgo_score >= 3:
        nivel = 'ALTO'
        color = 'red'
        mensaje = 'Su propiedad presenta varios factores de alto riesgo. Tome medidas preventivas de inmediato.'
        recomendaciones = 'Reportar la coladera tapada al Buzón. Preparar un kit de emergencia.'
    elif riesgo_score >= 1:
        nivel = 'MEDIO'
        color = 'yellow'
        mensaje = 'Existe riesgo por al menos un factor importante. Se recomienda estar atento en temporada de lluvias.'
        recomendaciones = 'Mantener limpio el frente de su casa. Guardar objetos de valor lejos del suelo.'
    else:
        nivel = 'BAJO'
        color = 'green'
        mensaje = 'Su propiedad esta con un minimo de riesgo sin embargo mantente al tanto de lo que sucede'
        recomendaciones = 'Mantengase atento, siga el protocolo de prevención por posibles casos'

#diccionario
    resultado_diagnostico = {
        'nivel': nivel,
        'mensaje': mensaje,
        'recomendaciones': recomendaciones,
        'color': color
    }
    return render_template('riesgo.html', 
                            title='Resultado Diagnóstico', 
                            resultado=resultado_diagnostico)
    
    
@app.route('/stats', methods=['GET'])
def stats():
    # 1. Obtener conteo de reportes por fecha (Día)
    # SQLite usa strftime para formatear fechas
    reportes_por_fecha = db.session.query(
        func.strftime('%Y-%m-%d', Buzon.timestamp).label('fecha'),
        func.count(Buzon.id).label('total')
    ).group_by('fecha').order_by('fecha').all()
    
    # 2. Preparar datos para la gráfica y la ecuación
    fechas = []
    totales = []
    dias_x = [] # Representación numérica de los días (1, 2, 3...) para la ecuación
    
    for i, reporte in enumerate(reportes_por_fecha):
        fechas.append(reporte.fecha)
        totales.append(reporte.total)
        dias_x.append(i + 1) # Día 1, Día 2, etc.

    # 3. Calcular la ecuación
    m, b, ecuacion = calcular_regresion_lineal(dias_x, totales)
    
    # 4. Predicción simple para el siguiente día (opcional)
    siguiente_dia = len(dias_x) + 1
    prediccion = m * siguiente_dia + b
    prediccion = max(0, round(prediccion, 2)) # No queremos predicciones negativas

    return render_template(
        "stats.html",
        title="Estadísticos",
        ecuacion=ecuacion,
        prediccion=prediccion,
        m=m,
        b=b,
        fechas=json.dumps(fechas),
        totales=json.dumps(totales)
    )
if __name__ == '__main__':
    with app.app_context():
        create_db() 
    app.run(debug=True)