# System Doctor

System Doctor es un asistente local de diagnóstico para Windows ejecutado desde Jupyter Notebook/JupyterLab. Examina indicadores actuales del equipo y propone posibles causas y acciones según la consulta del usuario.

## Funciones

- Lectura de CPU, memoria RAM, almacenamiento, batería y procesos activos.
- Alertas para uso elevado de CPU, RAM, disco y batería baja.
- Asistente de diagnóstico contextual en español.
- Resumen visual de salud general con barras de estado.
- Interfaz interactiva basada en `ipywidgets` dentro de JupyterLab.
- Procesamiento local: las métricas no se envían a Internet.

## Requisitos

- Windows
- Python 3.10 o posterior
- JupyterLab
- `psutil`
- `ipywidgets`

## Instalación

En PowerShell, instala las dependencias:

```powershell
py -m pip install jupyterlab psutil ipywidgets
```

## Ejecución

Desde la carpeta del proyecto, inicia JupyterLab:

```powershell
jupyter-lab System_Doctor.ipynb
```

Si el comando `jupyter-lab` no está disponible en la terminal actual, usa:

```powershell
& "$env:APPDATA\Python\Python314\Scripts\jupyter-lab.exe" System_Doctor.ipynb
```

En JupyterLab, abre `System_Doctor.ipynb` y ejecuta sus celdas en orden. La última celda muestra el panel interactivo.

## Consultas sugeridas

- `¿Por qué está lento el equipo?`
- `¿Hay problemas de memoria RAM?`
- `¿Cuánto espacio queda en disco?`
- `¿La CPU está causando calor?`
- `¿Cómo está la batería?`

## Estructura

```text
System-Doctor/
├── System_Doctor.ipynb   # Aplicación principal en Jupyter Notebook
├── main.py               # Respaldo de la interfaz de escritorio original
└── README.md             # Documentación del proyecto
```

## Nota sobre el diagnóstico

Las conclusiones se basan en una medición puntual y tienen carácter orientativo. Ante pantallas azules, reinicios, ruidos inusuales, sobrecalentamiento o riesgo de pérdida de datos, respalda la información importante y consulta a un técnico.
