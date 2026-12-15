import pytest

from services.cedula_service import (
    formatear_cedula,
    normalizar_cedula,
    normalizar_filtro_cedula,
)


@pytest.mark.parametrize(
    ('value', 'expected'),
    [
        ('1234567', '1234567'),
        ('12345678', '12345678'),
        ('1.234.567', '1234567'),
        ('01.234.567', '01234567'),
        ('12.345.678', '12345678'),
    ],
)
def test_normaliza_cedulas_de_siete_u_ocho_digitos(value, expected):
    assert normalizar_cedula(value) == expected


@pytest.mark.parametrize('value', [
    '123456',
    '123456789',
    '12.34.567',
    'V-1234567',
    '１２３４５６７',
])
def test_rechaza_cedulas_invalidas(value):
    with pytest.raises(ValueError, match='Cédula inválida'):
        normalizar_cedula(value)


@pytest.mark.parametrize(
    ('value', 'expected'),
    [
        ('1234567', '1.234.567'),
        ('12345678', '12.345.678'),
        ('01234567', '01.234.567'),
        ('12.345.678', '12.345.678'),
    ],
)
def test_formatea_cedulas_de_siete_u_ocho_digitos(value, expected):
    assert formatear_cedula(value) == expected


@pytest.mark.parametrize(
    ('value', 'expected'),
    [
        ('', ''),
        ('1234', '1234'),
        ('12.345', '12345'),
        ('12.345.678', '12345678'),
    ],
)
def test_normaliza_filtros_de_cedula_incluso_parciales(value, expected):
    assert normalizar_filtro_cedula(value) == expected


@pytest.mark.parametrize('value', ['123456789', '12..345', 'V-1234567', '１２３'])
def test_rechaza_filtros_de_cedula_fuera_de_regla(value):
    with pytest.raises(ValueError):
        normalizar_filtro_cedula(value)
