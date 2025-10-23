from flask import Flask, render_template, request, redirect, url_for, session, flash
import pandas as pd
import numpy as np
import joblib
from tensorflow.keras.models import load_model
from controllers.db_controller import *
from config import Config
from datetime import timedelta
import os
import traceback  # Para print errors

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = Config.SECRET_KEY
app.permanent_session_lifetime = timedelta(minutes=30)

print("Starting Flask app...")

# Verificación paths
models_dir = os.path.join(os.path.dirname(__file__), 'models')
if not os.path.exists(models_dir):
    print(f"ERROR: /models/ no existe. Ejecuta python train_model.py primero.")
    model = None
else:
    model_path = os.path.join(models_dir, 'model.h5')
    try:
        model = load_model(model_path)
        scaler_X = joblib.load(os.path.join(models_dir, 'scaler_X.pkl'))
        scaler_y = joblib.load(os.path.join(models_dir, 'scaler_y.pkl'))
        print("Modelo cargado exitosamente")
    except Exception as e:
        print(f"Error cargando modelo: {e}")
        print(traceback.format_exc())
        model = None

# Test DB connection al startup
try:
    test_conn = get_connection()
    test_conn.close()
    print("DB connection OK")
except Exception as e:
    print(f"ERROR DB connection: {e}")
    print(traceback.format_exc())

FEATURES = ['temperatura', 'temp_max_diaria', 'temp_min_diaria', 'prob_lluvia', 
            'precipitacion', 'viento', 'humedad']

def predict_next_day(last_24_df):
    print("DEBUG NN: Iniciando predicción")
    if model is None or len(last_24_df) == 0:
        print("DEBUG NN: Fallback - Sin modelo, usando promedio histórico")
        avg_temp = round(last_24_df['temperatura'].mean(), 1)
        max_prob = last_24_df['prob_lluvia'].max()
        weather = "Lluvioso" if max_prob > 10 else "Soleado"
        print(f"DEBUG NN: Fallback - Avg {avg_temp}°C, Max prob {max_prob:.1f}%, {weather}")
        return avg_temp, weather
    predictions = []
    current_data = last_24_df.iloc[-1][FEATURES].values.reshape(1, -1)
    print("DEBUG NN: Input shape", current_data.shape, "último temp", current_data[0][0])
    for i in range(24):
        try:
            current_scaled = scaler_X.transform(current_data)
            pred_scaled = model.predict(current_scaled, verbose=0)
            pred = scaler_y.inverse_transform(pred_scaled)[0]
            new_row = current_data[0].copy()
            new_row[0] = pred[0]
            new_row[3] = pred[1]
            current_data = new_row.reshape(1, -1)
            predictions.append(pred)
            if i < 3:
                print(f"DEBUG NN: Iter {i+1} - Temp {pred[0]:.1f}°C, Prob {pred[1]:.1f}%")
        except Exception as e:
            print(f"DEBUG NN: Error iter {i}: {e}")
            return None, None
    preds_df = pd.DataFrame(predictions, columns=['temp_pred', 'prob_pred'])
    avg_temp = round(preds_df['temp_pred'].mean(), 1)
    max_prob = preds_df['prob_pred'].max()
    weather = "Lluvioso" if max_prob > 10 else "Soleado"
    print(f"DEBUG NN: Final - Avg {avg_temp}°C, Max prob {max_prob:.1f}%, {weather}")
    return avg_temp, weather

@app.route('/')
def index():
    if 'user' not in session:
        return redirect(url_for('login'))
    return redirect(url_for('dashboard'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if login_user(request.form['nombre'], request.form['contrasena']):
            session['user'] = request.form['nombre']
            flash('Login exitoso')
            return redirect(url_for('dashboard'))
        flash('Credenciales inválidas')
    return render_template('login.html')

@app.route('/registrar', methods=['GET', 'POST'])
def registrar():
    if request.method == 'POST':
        if register_user(request.form['nombre'], request.form['correo'], request.form['contrasena']):
            flash('Usuario registrado')
            return redirect(url_for('login'))
        flash('Error: Usuario o correo existe')
    return render_template('registrar.html')

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    clima_data = get_all_clima()
    temp_pred, weather_pred = None, None
    if request.args.get('predict'):
        print("DEBUG ROUTE: Predict activado - Parám", request.args.get('predict'))
        last_24 = get_last_24_records()
        print("DEBUG ROUTE: Últimos 24 registros:", len(last_24))
        temp_pred, weather_pred = predict_next_day(last_24)
        print(f"DEBUG ROUTE: Predicción lista - Temp {temp_pred}, Weather {weather_pred}")
    return render_template('dashboard.html', data=clima_data, temp=temp_pred, weather=weather_pred)

@app.route('/editar/<int:record_id>', methods=['GET', 'POST'])
def editar(record_id):
    if 'user' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        kwargs = {}
        for key in ['temperatura', 'temp_max_diaria', 'temp_min_diaria', 'prob_lluvia', 'precipitacion', 'viento', 'humedad']:
            val = request.form.get(key)
            if val:
                kwargs[key] = float(val) if '.' in str(val) else int(val)
        if update_clima(record_id, **kwargs):
            flash('Registro actualizado')
        else:
            flash('Error al actualizar')
        return redirect(url_for('dashboard'))
    record = get_record_by_id(record_id)
    if record is None:
        flash('Registro no encontrado')
        return redirect(url_for('dashboard'))
    return render_template('editar.html', record=record)

@app.route('/reporte')
def reporte():
    if 'user' not in session:
        return redirect(url_for('login'))
    data = get_all_clima()
    return render_template('reporte.html', data=data)

@app.route('/add_clima', methods=['POST'])
def add_clima():
    if 'user' not in session:
        flash('No autenticado')
        return redirect(url_for('login'))
    records = []
    num_fields = int(request.form.get('num_registros', 5))
    for i in range(1, num_fields + 1):
        fecha = request.form.get(f'fecha{i}')
        hora = request.form.get(f'hora{i}')
        records.append((fecha, hora, float(request.form.get(f'temperatura{i}', 0)), 
                        float(request.form.get(f'temp_max{i}', 21)), float(request.form.get(f'temp_min{i}', 15)),
                        int(request.form.get(f'prob_lluvia{i}', 10)), float(request.form.get(f'precipitacion{i}', 0)),
                        float(request.form.get(f'viento{i}', 10)), int(request.form.get(f'humedad{i}', 80))))
    try:
        add_clima_records(records)
        flash(f'Agregados {len(records)} registros')
    except ValueError as ve:
        flash(str(ve))
    except Exception as e:
        flash(f'Error: {e}')
    return redirect(url_for('dashboard'))

@app.route('/delete_clima/<int:record_id>')
def delete_clima(record_id):
    if 'user' not in session:
        return redirect(url_for('login'))
    delete_clima(record_id)
    flash('Eliminado')
    return redirect(url_for('dashboard'))

@app.route('/logout')
def logout():
    session.pop('user', None)
    flash('Sesión cerrada')
    return redirect(url_for('login'))

if __name__ == '__main__':
    print("Flask server starting...")
    app.run(debug=True)