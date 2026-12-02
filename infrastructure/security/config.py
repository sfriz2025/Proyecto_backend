import os

from dotenv import load_dotenv

load_dotenv()

# Estas opciones controlan las expiraciones, el bloqueo de login y la entrega de correo.
JWT_SECRET = os.getenv("JWT_SECRET", "").strip()
ACCESS_TOKEN_MINUTOS = int(os.getenv("ACCESS_TOKEN_MINUTOS", "15"))
REFRESH_TOKEN_DIAS = int(os.getenv("REFRESH_TOKEN_DIAS", "7"))
RECUPERACION_TOKEN_MINUTOS = int(os.getenv("RECUPERACION_TOKEN_MINUTOS", "20"))
LOGIN_MAX_INTENTOS = int(os.getenv("LOGIN_MAX_INTENTOS", "5"))
LOGIN_BLOQUEO_MINUTOS = int(os.getenv("LOGIN_BLOQUEO_MINUTOS", "15"))
REFRESH_COOKIE_SECURE = os.getenv("REFRESH_COOKIE_SECURE", "false").lower() == "true"
SMTP_HOST = os.getenv("SMTP_HOST", "localhost")
SMTP_PORT = int(os.getenv("SMTP_PORT", "1025"))
SMTP_FROM = os.getenv("SMTP_FROM", "no-reply@foodcart.local")
PASSWORD_RESET_URL = os.getenv("PASSWORD_RESET_URL", "http://localhost:3000/reset-password")

if len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET debe tener al menos 32 caracteres y configurarse en el entorno.")

if (
    min(
        ACCESS_TOKEN_MINUTOS,
        REFRESH_TOKEN_DIAS,
        RECUPERACION_TOKEN_MINUTOS,
        LOGIN_MAX_INTENTOS,
        LOGIN_BLOQUEO_MINUTOS,
    )
    <= 0
):
    raise ValueError("Los tiempos y límites de autenticación deben ser mayores que cero.")

CORS_ORIGINS = [
    origen.strip()
    for origen in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    if origen.strip()
]

# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Acá se leen los valores que controlan la autenticación.
# => JWT_SECRET permite firmar y verificar. Los tiempos definen cuánto duran los tokens y cuánto
# puede durar un bloqueo.
# => SMTP configura el envío de recuperación y CORS indica qué orígenes acepta la API.
