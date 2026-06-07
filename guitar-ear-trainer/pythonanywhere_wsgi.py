# ============================================================================
# PythonAnywhere WSGI configuration — Guitar Ear Trainer
# ----------------------------------------------------------------------------
# You do NOT upload this file as-is. On PythonAnywhere, open the "Web" tab ->
# click the "WSGI configuration file" link -> DELETE everything in it -> paste
# the code below -> replace YOURUSERNAME with your real username -> Save.
# (See DEPLOY_PYTHONANYWHERE.md, step 5.)
# ============================================================================

import sys

# Folder that contains app.py (after you unzip the project in your home dir).
project_home = '/home/YOURUSERNAME/guitar-ear-trainer'
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Flask's application object is called `app` in app.py;
# WSGI servers look for a variable named `application`.
from app import app as application
