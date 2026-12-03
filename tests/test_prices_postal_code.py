# pylint: disable=C0116,C0114
"""Offline tests for get_prices and the postal code."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

import gas_station_spain_api as gss


def _session(method, payload):
    response = MagicMock(status=200)
    response.json = AsyncMock(return_value=payload)
    session = MagicMock()
    setattr(session, method, AsyncMock(return_value=response))
    session.close = AsyncMock()
    return session


STATION = {
    "eessId": 1234,
    "rotulo": "REPSOL",
    "direccion": "CALLE EJEMPLO, 1",
    "provincia": "BALEARS (ILLES)",
    "coordenadaX": 2.65,
    "coordenadaY": 39.57,
    "localidad": "PALMA ",
    "codPostal": "07001",
    "precioGasoleoA": 1.869,
    "precioGasolina95E5": 1.599,
    "precioGasolina98E5": None,
    "precioAdb": 0.0,
}


@pytest.mark.asyncio
async def test_get_prices_returns_all_sold_products():
    with patch("gas_station_spain_api.gas_station._create_session", return_value=_session("get", STATION)):
        prices = await gss.get_prices(1234)
    assert prices == {4: 1.869, 1: 1.599, 26: 0.0}


@pytest.mark.asyncio
async def test_get_gas_station_has_postal_code():
    with patch("gas_station_spain_api.gas_station._create_session", return_value=_session("get", STATION)):
        station = await gss.get_gas_station(1234)
    assert station.postal_code == "07001"


@pytest.mark.asyncio
async def test_get_gas_stations_has_postal_code():
    listed = {
        "id": 1234,
        "rotulo": "REPSOL",
        "direccion": "CALLE EJEMPLO, 1",
        "provincia": "BALEARS (ILLES)",
        "coordenadaX_dec": 2.65,
        "coordenadaY_dec": 39.57,
        "localidad": "PALMA",
        "codPostal": "07001",
    }
    payload = {"estaciones": [{"estacion": listed}]}
    with patch("gas_station_spain_api.gas_station._create_session", return_value=_session("post", payload)):
        stations = await gss.get_gas_stations(province_id=7)
    assert stations[0].postal_code == "07001"


@pytest.mark.asyncio
@pytest.mark.parametrize("product_id, key", [(16, "precioBioetanol"), (22, "precioHidrogeno")])
async def test_get_price_bioethanol_and_hydrogen(product_id, key):
    with patch("gas_station_spain_api.gas_station._create_session", return_value=_session("get", {key: 1.5})):
        assert await gss.get_price(1234, product_id) == 1.5


@pytest.mark.asyncio
async def test_get_prices_by_province():
    payload = {
        "estaciones": [
            {"precio": 1.549, "estacion": {"id": 2225}},
            {"precio": 1.715, "estacion": {"id": 2352}},
            {"precio": None, "estacion": {"id": 9999}},
        ]
    }
    session = _session("post", payload)
    with patch("gas_station_spain_api.gas_station._create_session", return_value=session):
        prices = await gss.get_prices_by_province(17, 4)
    assert prices == {2225: 1.549, 2352: 1.715}
    assert session.post.await_args.kwargs["json"]["idProvincia"] == 17
    assert session.post.await_args.kwargs["json"]["idProducto"] == 4
