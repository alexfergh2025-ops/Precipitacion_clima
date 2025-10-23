# Predictor Climático con Machine Learning (Proyecto Clima Huancayo)
Descripción General
Este proyecto es un sistema web completo desarrollado con Flask y Machine Learning para predecir el clima del día siguiente en Huancayo (Perú), basado en datos horarios de temperatura, probabilidad de lluvia, viento y humedad. Como experto en machine learning, he diseñado una red neuronal feedforward (con capas Dense y dropout para regularización) entrenada en TensorFlow/Keras, que realiza predicciones autoregresivas: itera 24 pasos para simular el "mañana", promediando temperatura y evaluando riesgo de lluvia (>10% prob → "Lluvioso"; sino, "Soleado").
El sistema incluye autenticación de usuarios, CRUD (crear, leer, actualizar, eliminar) en MySQL, y una UI responsive con Tailwind CSS + Font Awesome. La predicción es el foco principal, actualizándose dinámicamente con nuevos datos (e.g., editar prob_lluvia=25% cambia a "Lluvioso").
Tecnologías Clave:

Backend: Flask (web server), MySQL (DB), TensorFlow/Keras (ML).
Frontend: Jinja2 templates, Tailwind CSS (estilos), Font Awesome (iconos).
ML: Red neuronal simple para series temporales (MAE ~0.85°C en temp test con 72 muestras).

El modelo se entrena en train_model.py (usa clima.csv para shift targets y escalado StandardScaler), guarda en /models/, y se carga en runtime para predicciones.
Características

Predicción ML: Botón "Generar Predicción" arriba en dashboard – itera 24h desde últimos 24 registros DB, predice temp promedio y soleado/lluvioso con iconos dinámicos (fa-sun/fa-cloud-rain).
CRUD Completo: Agregar (mín. 5 registros), editar (form detallado en editar.html), eliminar, reporte (tabla completa).
Autenticación: Login/registro simple (usuarios en DB).
UI Moderna: Responsive (mobile-first), gradientes para predicción (amarillo soleado/rojo lluvioso).
Robustez ML: Entrenamiento con validación temporal (80/20 split), dropout anti-sobreajuste, fallback si modelo falla (promedio histórico).
Dinámico: Edits/add cambian DB → Re-predicción refleja (e.g., viento alto sube varianza en iteraciones).

Requisitos

Python 3.11+
MySQL 8.0+ (servidor local).
Dependencias: Ver requirements.txt (Flask, TensorFlow, pandas, scikit-learn, joblib, mysql-connector-python, matplotlib).

Instalación

Clona/Descarga el Proyecto:
textgit clone <repo>  # O descarga ZIP
cd proyecto_clima

Instala Dependencias:
textpip install -r requirements.txt

Configura MySQL:

Crea DB: Abre MySQL Workbench/Terminal (mysql -u root -p).
Ejecuta clima.sql (crea DB 'clima', tabla clima_huancayo_horario con 72 registros de prueba, tabla usuarios).
textUSE clima;
SELECT COUNT(*) FROM clima_huancayo_horario;  # Debe ser 72



Configura config.py:

Edita MYSQL_PASSWORD = 'tu_password'.


Entrena el Modelo ML:
textpython train_model.py

Output: "Datos cargados, shape: (72, 9)", "MAE temp test: 0.85°C", "Modelo guardado en: models/model.h5".
Abre models/training_plots.png: Loss bajando a ~0.04 (val), MAE ~0.18 (convergencia estable).


Ejecuta la App:
textpython app.py

Output: "Modelo cargado exitosamente", "DB connection OK", "* Running on http://127.0.0.1:5000".



Uso

Accede: http://127.0.0.1:5000 → Registra usuario (e.g., 'admin'/'pass') → Login.
Dashboard:

Predicción (Arriba): Clic "Generar Predicción" → Recarga, ejecuta NN → Muestra div grande con temp promedio (e.g., 18.5°C) y "Soleado/Lluvioso" (icono dinámico).
Agregar Registros: Form para 5+ rows (fecha, hora, temp, prob_lluvia; defaults para otros) → Submit → Flash "Agregados 5", re-predicción usa nuevos datos.
Tabla (Abajo): Lista registros con enlaces "Editar" (a editar.html) / "Eliminar".


Editar: Clic "Editar" en tabla → editar.html con form prellenado (todos campos) → Submit → Actualiza DB, regresa dashboard con tabla reflejando cambio → Re-predice para ver impacto.
Reporte: Tabla completa de todos registros (total count).
Logout: Cierra sesión.

Ejemplo ML: Datos base (22/10/2025, temp~17°C, prob~8%) → Predicción "18.5°C, Soleado". Edita último registro (prob_lluvia=25) → Re-predice "18.2°C, Lluvioso" (max_prob >10%).
Estructura del Proyecto
textproyecto_clima/
├── app.py                  # Servidor Flask (routes, predicción NN)
├── config.py               # Configs (DB, secrets)
├── train_model.py          # Entrenamiento NN (TensorFlow, gráfica loss)
├── requirements.txt        # Dependencias
├── clima.sql               # Schema + inserts (MySQL)
├── clima.csv               # Datos para training
├── models/                 # Generado (model.h5, scalers.pkl, training_plots.png)
├── controllers/
│   └── db_controller.py    # Lógica DB (CRUD, formateo fecha/hora)
├── templates/
│   ├── base.html           # Layout (Tailwind + Font Awesome)
│   ├── login.html          # Form login
│   ├── registrar.html      # Form registro
│   ├── dashboard.html      # Predicción > Add > Tabla
│   ├── editar.html         # Form edición detallada
│   └── reporte.html        # Tabla reporte
└── static/
    └── js/
        └── script.js       # Dynamic forms + confirm delete
Detalles de Machine Learning

Modelo: Red feedforward para regresión multi-output (temp_next, prob_next).

Arquitectura: Input (7 features) → Dense(64, ReLU) + Dropout(0.2) → Dense(32, ReLU) + Dropout(0.1) → Dense(2, linear).
Entrenamiento: 1000 epochs, Adam optimizer, MSE loss, MAE metric, batch=8, val_split=0.2.
Preparación: Shift(-1) para targets, StandardScaler para X/y (media=0, std=1).
Predicción: Autoregresiva (itera 24h actualizando temp/prob en input), avg temp, max prob >10% = Lluvioso.


Rendimiento: Con 72 muestras (3 días), MAE test temp ~0.85°C, prob ~1.2%. Para prod, agrega más datos/LSTM para secuencias largas.
Fallback: Si modelo falla, usa promedio histórico de últimos 24 (e.g., 18°C, Soleado).

Troubleshooting

App No Arranca: Verifica prints startup ("Modelo cargado", "DB OK"). Si error TF: pip install tensorflow==2.15.0. DB: Chequea password en config.py, MySQL running.
Predicción None: Clic "Generar" → Consola Flask: "DEBUG ROUTE: Predict activado" + "DEBUG NN: Final - Avg XX°C". Si None, re-entrena o agrega registros.
Edición Falla: Verifica SQL ejecutado (72 rows). Hora formateada como "00:00".
Warnings Consola Browser: Ignora (Tailwind dev, headers cache – no bloquean).
No Datos: mysql -u root -p → USE clima; INSERT INTO ... desde clima.sql.

Contribuciones y Mejoras

Escala ML: Agrega LSTM para secuencias largas: Cambia modelo a LSTM(50, input_shape=(24,7)).
Prod: Hash passwords (bcrypt), HTTPS, re-entrena diario con nuevos datos.
Issues: Abre ticket con logs consola Flask/browser.