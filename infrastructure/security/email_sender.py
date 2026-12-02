import smtplib
from email.message import EmailMessage
from urllib.parse import urlencode

from infrastructure.security.config import PASSWORD_RESET_URL, SMTP_FROM, SMTP_HOST, SMTP_PORT


# Construye el enlace que recibe el usuario y lo envía mediante el servidor SMTP configurado.
def enviar_enlace_recuperacion(correo: str, token: str) -> None:
    query = urlencode({"token": token})
    separador = "&" if "?" in PASSWORD_RESET_URL else "?"
    enlace = f"{PASSWORD_RESET_URL}{separador}{query}"

    mensaje = EmailMessage()
    mensaje["Subject"] = "Restablece tu contraseña de FoodCart"
    mensaje["From"] = SMTP_FROM
    mensaje["To"] = correo
    mensaje.set_content(
        "Solicitaste cambiar tu contraseña de FoodCart. "
        f"Usa este enlace dentro del plazo indicado: {enlace}\n\n"
        "Si no solicitaste este cambio, ignora este correo."
    )
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=5) as servidor:
        servidor.send_message(mensaje)


# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Este archivo arma el enlace de recuperación y lo envía al correo de la cuenta por SMTP.
# => Si la API se ejecuta con Compose, puedes abrir Mailpit en localhost:8025 y ver el mensaje que
# genera /auth/recuperar.
