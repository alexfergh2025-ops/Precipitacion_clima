import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense, Dropout
import tensorflow as tf
import joblib
import os

os.makedirs('models', exist_ok=True)

df = pd.read_csv('clima.csv', sep=';')
df['fecha'] = pd.to_datetime(df['fecha'], format='%d/%m/%Y')
print('Datos cargados, shape:', df.shape)
print(df.head(3))

df['temp_next'] = df['temperatura'].shift(-1)
df['prob_next'] = df['prob_lluvia'].shift(-1)
df = df.dropna()
print('Después de shift, shape:', df.shape)

features = ['temperatura', 'temp_max_diaria', 'temp_min_diaria', 'prob_lluvia', 
            'precipitacion', 'viento', 'humedad']
X = df[features].values
y = df[['temp_next', 'prob_next']].values

split_idx = int(0.8 * len(X))
X_train, X_test = X[:split_idx], X[split_idx:]
y_train, y_test = y[:split_idx], y[split_idx:]

scaler_X = StandardScaler().fit(X_train)
X_train_scaled = scaler_X.transform(X_train)
X_test_scaled = scaler_X.transform(X_test)
scaler_y = StandardScaler().fit(y_train)
y_train_scaled = scaler_y.transform(y_train)
y_test_scaled = scaler_y.transform(y_test)
print('Shape train/test:', X_train_scaled.shape, X_test_scaled.shape)

model = Sequential([
    Dense(64, activation='relu', input_shape=(len(features),)),
    Dropout(0.2),
    Dense(32, activation='relu'),
    Dropout(0.1),
    Dense(2)
])
model.compile(optimizer='adam', loss='mse', metrics=['mae'])
model.summary()

history = model.fit(X_train_scaled, y_train_scaled, epochs=1000, 
                    validation_split=0.2, batch_size=8, verbose=1)

train_loss = history.history['loss'][-1]
val_loss = history.history['val_loss'][-1]
print(f'Pérdida final train: {train_loss:.4f}, val: {val_loss:.4f}')

y_pred_scaled = model.predict(X_test_scaled)
y_pred = scaler_y.inverse_transform(y_pred_scaled)
mae_temp = np.mean(np.abs(y_pred[:, 0] - y_test[:, 0]))
mae_prob = np.mean(np.abs(y_pred[:, 1] - y_test[:, 1]))
print(f'MAE temp test: {mae_temp:.2f}°C, MAE prob: {mae_prob:.2f}%')

plt.figure(figsize=(12, 4))
plt.subplot(1, 2, 1)
plt.plot(history.history['loss'], label='Train Loss')
plt.plot(history.history['val_loss'], label='Val Loss')
plt.title('Evolución de la Pérdida')
plt.legend()
plt.subplot(1, 2, 2)
plt.plot(history.history['mae'], label='Train MAE')
plt.plot(history.history['val_mae'], label='Val MAE')
plt.title('Evolución del MAE')
plt.legend()
plt.tight_layout()
plt.savefig('models/training_plots.png')
plt.show()

model_path = os.path.join('models', 'model.h5')
model.save(model_path)
joblib.dump(scaler_X, os.path.join('models', 'scaler_X.pkl'))
joblib.dump(scaler_y, os.path.join('models', 'scaler_y.pkl'))
print(f'Modelo guardado en: {model_path}')
print('¡Entrenamiento completado!')