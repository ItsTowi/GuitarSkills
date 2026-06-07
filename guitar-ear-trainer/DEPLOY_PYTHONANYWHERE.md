# Subir Guitar Ear Trainer a PythonAnywhere (gratis)

Guía paso a paso. Tardarás ~10 minutos y no necesitas saber de servidores.
Al terminar tendrás tu app en `https://TUUSUARIO.pythonanywhere.com`, accesible
para cualquiera y con micrófono funcionando (HTTPS).

> Sustituye **TUUSUARIO** por tu nombre de usuario real en todos los pasos.

---

## 1. Crea la cuenta gratuita
Ve a https://www.pythonanywhere.com y regístrate con el plan **"Beginner"**
(gratis, sin tarjeta). El nombre de usuario que elijas será tu dominio:
`https://TUUSUARIO.pythonanywhere.com`.

## 2. Sube el código
1. Abre la pestaña **Files**.
2. Arriba, en *"Upload a file"* (estás en `/home/TUUSUARIO`), sube el archivo
   **`guitar-ear-trainer.zip`**.
3. Abre una terminal: pestaña **Consoles** → **Bash**.
4. Descomprime y comprueba:
   ```bash
   unzip guitar-ear-trainer.zip
   ls guitar-ear-trainer
   ```
   Debe aparecer `app.py`, `music_theory.py`, `templates`, etc.

## 3. (Solo si luego da error) instala Flask
PythonAnywhere ya trae Flask. Si más adelante ves *"No module named flask"*,
vuelve a la consola Bash y ejecuta:
```bash
pip install --user Flask
```

## 4. Crea la Web app
1. Pestaña **Web** → **Add a new web app** → **Next**.
2. Dominio: acepta `TUUSUARIO.pythonanywhere.com` → **Next**.
3. Framework: elige **Manual configuration** (¡NO elijas "Flask"!) → **Next**.
4. Versión de Python: la más alta disponible (p. ej. **Python 3.10**) → **Next**.

## 5. Apunta la app a tu código (archivo WSGI)
1. En la pestaña **Web**, baja a la sección **Code** y haz clic en el enlace del
   **WSGI configuration file** (algo como
   `/var/www/TUUSUARIO_pythonanywhere_com_wsgi.py`).
2. **Borra todo** lo que haya y pega esto (cambia `TUUSUARIO`):
   ```python
   import sys
   project_home = '/home/TUUSUARIO/guitar-ear-trainer'
   if project_home not in sys.path:
       sys.path.insert(0, project_home)
   from app import app as application
   ```
3. Pulsa **Save** (arriba a la derecha).
4. (Opcional pero recomendado) En la pestaña **Web**, escribe en
   **Source code** y **Working directory**: `/home/TUUSUARIO/guitar-ear-trainer`.

## 6. Fuerza HTTPS (imprescindible para el micrófono)
En la pestaña **Web**, sección **Security**, activa **Force HTTPS**.
El micrófono del navegador solo funciona sobre HTTPS.

## 7. Recarga la app
Pulsa el botón verde grande **Reload TUUSUARIO.pythonanywhere.com**.

## 8. Pruébalo
Abre `https://TUUSUARIO.pythonanywhere.com`, acepta el permiso de micrófono,
elige instrumento/modo y pulsa **Random Note**.

---

## Mantenerla viva (plan gratuito)
En el plan gratis las web apps **caducan al cabo de ~1 mes**. Entra cada cierto
tiempo a la pestaña **Web** y pulsa el botón **"Run until 3 months from today"**
(o el de "extender"). No se borra nada: solo la reactiva.

## Si algo falla
- **Sale una página de error:** pestaña **Web** → enlace **Error log** (abajo).
  Casi siempre es la ruta del WSGI o el usuario mal escrito en el paso 5.
- **"No module named flask":** haz el paso 3 y vuelve a **Reload**.
- **El micrófono no arranca:** confirma que entras por `https://` y que activaste
  *Force HTTPS* (paso 6).
- **Cambiaste un archivo:** cada vez que edites código, vuelve a pulsar **Reload**.

## Actualizar la app en el futuro
Sube un `.zip` nuevo (o usa `git pull` si la subes desde GitHub), descomprime
encima en la consola Bash y pulsa **Reload**.
