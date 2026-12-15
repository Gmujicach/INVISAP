import re


_CEDULA_DIGITOS = re.compile(r'^[0-9]{7,8}$')
_CEDULA_FORMATADA = re.compile(r'^[0-9]{1,2}\.[0-9]{3}\.[0-9]{3}$')


def normalizar_cedula(valor):
    """Valida una cédula de 7 u 8 dígitos y devuelve solo los dígitos."""
    texto = str(valor or '').strip()
    if _CEDULA_DIGITOS.fullmatch(texto):
        return texto
    if _CEDULA_FORMATADA.fullmatch(texto):
        return texto.replace('.', '')
    raise ValueError('Cédula inválida. Debe tener 7 u 8 dígitos numéricos.')


def normalizar_filtro_cedula(valor):
    """Quita puntos de un filtro parcial de cédula sin aceptar otros caracteres."""
    texto = str(valor or '').strip()
    if not texto:
        return ''
    if '.' in texto and not re.fullmatch(
        r'(?:[0-9]{1,3}\.[0-9]{3}|[0-9]{1,2}\.[0-9]{3}\.[0-9]{1,3})',
        texto,
    ):
        raise ValueError('El filtro de cédula tiene un formato de puntos inválido.')
    digitos = texto.replace('.', '')
    if not re.fullmatch(r'[0-9]{1,8}', digitos):
        raise ValueError('El filtro de cédula solo admite hasta 8 dígitos.')
    return digitos


def formatear_cedula(valor):
    """Presenta cédulas válidas agrupando sus dígitos de tres en tres."""
    if valor is None or valor == '':
        return ''
    try:
        digitos = normalizar_cedula(valor)
    except ValueError:
        return str(valor)
    return f'{digitos[:-6]}.{digitos[-6:-3]}.{digitos[-3:]}'
