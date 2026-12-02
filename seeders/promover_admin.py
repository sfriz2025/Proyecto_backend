import argparse

from infrastructure.database import SessionLocal
from infrastructure.repositories.usuarios_repository import UsuarioSQLRepository


# Herramienta de consola que actualiza el rol leído por la API en las solicitudes autenticadas.
def main() -> int:
    parser = argparse.ArgumentParser(
        description="Asigna el rol admin a una cuenta existente (requiere acceso a la BD)."
    )
    parser.add_argument("correo", help="Correo de la cuenta que se promoverá a admin")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        resultado = UsuarioSQLRepository(db).buscar_por_correo(args.correo)
        if resultado is None:
            print("No existe un usuario registrado con ese correo.")
            return 1
        usuario, _ = resultado
        usuario.rol = "admin"
        db.commit()
        print("Rol admin asignado.")
        return 0
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())

# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Este script se ejecuta en consola con el correo de un usuario ya registrado.
# => Guarda el rol admin en la base. Las dependencias de FastAPI leen ese rol cuando el usuario
# entra a una ruta protegida.
