# Gusanito Saber Pro - Biofísica Básica

Aplicación en Python/Streamlit para hacer preguntas tipo Saber Pro mediante un juego estilo gusanito.

## Instalación

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Archivos

- `app.py`: aplicación principal.
- `questions.json`: banco editable de preguntas.
- `requirements.txt`: dependencias.

## Funciones

- Temporizador por pregunta.
- Opciones A, B, C y D como objetivos del gusanito.
- Penalización por choque, tiempo agotado, inactividad o respuesta incorrecta.
- Cálculo automático de nota sobre 5.0.
- Informe PDF con retroalimentación por pregunta.


## Solución si Streamlit Cloud muestra "Error installing requirements"

Ese error suele aparecer cuando alguna versión exacta del archivo `requirements.txt`
no es compatible con la versión de Python usada por Streamlit Cloud.

Esta versión corrige el problema dejando dependencias sin fijar:

```txt
streamlit
reportlab
```

También se agrega `runtime.txt` con:

```txt
python-3.11
```

Después de subir los cambios a GitHub, en Streamlit Cloud entra a:
**Manage app > Reboot app**.
