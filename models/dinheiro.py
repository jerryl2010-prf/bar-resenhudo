"""Conversões monetárias consistentes para valores em reais."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


CENTAVO = Decimal("0.01")


def converter_preco(valor) -> Decimal:
    """Converte números ou texto com vírgula/ponto em reais, arredondados a centavos."""
    try:
        if isinstance(valor, Decimal):
            decimal = valor
        else:
            decimal = Decimal(str(valor).strip().replace(",", "."))
        if not decimal.is_finite():
            raise ValueError("O preço precisa ser um número finito.")
        if decimal < 0:
            raise ValueError("O preço não pode ser negativo.")
        return decimal.quantize(CENTAVO, rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError, AttributeError) as erro:
        raise ValueError("Informe um preço válido, como 18,50.") from erro


def formatar_preco(valor) -> str:
    """Formata um valor monetário como reais, com duas casas decimais."""
    return f"R$ {converter_preco(valor):.2f}".replace(".", ",")
