from domain.platillos_domain import Platillo


def test_ahorro_dinero_platillo():
    platillo = Platillo(
        id=1,
        nombre="Sushi",
        categoria="japonesa",
        tiempo_restaurante_min=30,
        tiempo_casa_min=90,
        precio_restaurante=10000.0,
        costo_estimado_casa=15000.0,
    )

    assert platillo.ahorro_dinero() == 5000.0
