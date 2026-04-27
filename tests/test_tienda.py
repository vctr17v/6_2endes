import json
from unittest.mock import mock_open, patch

import pytest

from tienda import (
    PedidoInvalidoError,
    ProductoNoDisponibleError,
    aplicar_descuento,
    calcular_envio,
    calcular_subtotal,
    calcular_total,
    cargar_pedido,
    guardar_pedido,
    obtener_producto,
)


@pytest.fixture
def lineas_pedido_valido():
    return [
        {"producto": "teclado", "cantidad": 2},
        {"producto": "raton", "cantidad": 1},
    ]


def test_obtener_producto_existente_devuelve_datos_producto():
    producto = obtener_producto("teclado")
    assert producto["precio"] == 25.0
    assert producto["stock"] == 10


def test_obtener_producto_inexistente_lanza_key_error():
    with pytest.raises(KeyError):
        obtener_producto("camara")


def test_calcular_subtotal_pedido_valido(lineas_pedido_valido):
    assert calcular_subtotal(lineas_pedido_valido) == 65.0


def test_calcular_subtotal_cantidad_en_limite_stock():
    lineas = [{"producto": "monitor", "cantidad": 5}]
    assert calcular_subtotal(lineas) == 600.0


def test_calcular_subtotal_pedido_vacio_lanza_error():
    with pytest.raises(PedidoInvalidoError):
        calcular_subtotal([])


@pytest.mark.parametrize("cantidad", [0, -1])
def test_calcular_subtotal_cantidad_no_valida_lanza_error(cantidad):
    lineas = [{"producto": "teclado", "cantidad": cantidad}]
    with pytest.raises(PedidoInvalidoError):
        calcular_subtotal(lineas)


def test_calcular_subtotal_stock_insuficiente_lanza_error():
    lineas = [{"producto": "monitor", "cantidad": 6}]
    with pytest.raises(ProductoNoDisponibleError):
        calcular_subtotal(lineas)


def test_calcular_subtotal_producto_inexistente_lanza_key_error():
    lineas = [{"producto": "tablet", "cantidad": 1}]
    with pytest.raises(KeyError):
        calcular_subtotal(lineas)


@pytest.mark.parametrize(
    "subtotal,es_vip,cupon,esperado",
    [
        (100, False, None, 100.0),
        (100, True, None, 90.0),
        (100, False, "PROMO5", 95.0),
        (100, True, "PROMO10", 80.0),
        (200, True, "PROMO10", 160.0),
    ],
)
def test_aplicar_descuento_parametrizado(subtotal, es_vip, cupon, esperado):
    assert aplicar_descuento(subtotal, es_vip=es_vip, cupon=cupon) == esperado


@pytest.mark.parametrize(
    "subtotal,provincia,urgente,esperado",
    [
        (100, "madrid", False, 0.0),
        (99.99, "madrid", False, 6.5),
        (120, "canarias", False, 8.0),
        (80, "baleares", True, 19.5),
        (120, "CANARIAS", True, 13.0),
    ],
)
def test_calcular_envio_parametrizado(subtotal, provincia, urgente, esperado):
    assert calcular_envio(subtotal, provincia, urgente=urgente) == esperado


def test_calcular_total_pedido_valido(lineas_pedido_valido):
    assert calcular_total(lineas_pedido_valido, "madrid") == 71.5


def test_calcular_total_con_descuento_y_envio_tras_descuento():
    lineas = [{"producto": "teclado", "cantidad": 4}]
    assert calcular_total(lineas, "madrid", es_vip=True) == 96.5


def test_calcular_total_propagacion_error_pedido_vacio():
    with pytest.raises(PedidoInvalidoError):
        calcular_total([], "madrid")


def test_guardar_pedido_mockeando_escritura_fichero():
    pedido = {"lineas": [{"producto": "usb", "cantidad": 2}]}
    m_open = mock_open()

    with patch("tienda.open", m_open, create=True), patch("tienda.json.dump") as dump_mock:
        resultado = guardar_pedido("pedido.json", pedido)

    assert resultado is True
    m_open.assert_called_once()
    dump_mock.assert_called_once_with(pedido, m_open(), ensure_ascii=False, indent=2)


def test_cargar_pedido_mockeando_lectura_fichero():
    pedido_esperado = {"cliente": "Ana", "lineas": [{"producto": "raton", "cantidad": 1}]}
    m_open = mock_open(read_data=json.dumps(pedido_esperado))

    with patch("tienda.open", m_open, create=True), patch("tienda.json.load", return_value=pedido_esperado) as load_mock:
        pedido = cargar_pedido("pedido.json")

    assert pedido == pedido_esperado
    m_open.assert_called_once()
    load_mock.assert_called_once()
