from pydantic import BaseModel, ConfigDict, Field, SecretStr

from presentation.schemas.cuentas_shemas import CuentaCreate


class RegistroCreate(CuentaCreate):
    model_config = ConfigDict(extra="forbid")

    contrasena: SecretStr = Field(min_length=12, max_length=128)


class RegistroResponse(BaseModel):
    usuario_id: int
    cuenta_id: int
    correo: str


class LoginCreate(BaseModel):
    correo: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=150)
    contrasena: SecretStr = Field(min_length=1, max_length=128)


class UsuarioAutenticadoResponse(BaseModel):
    usuario_id: int
    cuenta_id: int
    correo: str
    nombre_titular: str
    rol: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    usuario: UsuarioAutenticadoResponse


class RecuperacionSolicitud(BaseModel):
    correo: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=150)


class RecuperacionConfirmacion(BaseModel):
    token: SecretStr = Field(min_length=20, max_length=4096)
    nueva_contrasena: SecretStr = Field(min_length=12, max_length=128)


class MensajeResponse(BaseModel):
    mensaje: str
