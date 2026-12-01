import re


def cpf_valido(valor):
    valor = valor.strip()
    if not re.fullmatch(r'([0-9]{11}|[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2})', valor):
        return False
    cpf = re.sub(r'[^0-9]', '', valor)
    if len(set(cpf)) == 1:
        return False
    for tamanho in (9, 10):
        soma = sum(int(cpf[i]) * (tamanho + 1 - i) for i in range(tamanho))
        resto = soma % 11
        if int(cpf[tamanho]) != (0 if resto < 2 else 11 - resto):
            return False
    return True
