import re
import sys

palavras_reservadas = {
    'int', 'real', 'bool', 'str',
    'if', 'else', 'for', 'while',
    'print', 'read',
    'true', 'false',
    'AND', 'OR'
}

especificacao_tokens = [
    ('comentario',     r'@[^\n]*'),
    ('texto',          r'"[^"]*"'),
    ('numero_real',    r'\d+\.\d+'),
    ('natural',        r'\d+'),
    ('<-',             r'<-'),
    ('..',             r'\.\.'),
    ('op_relacional',  r'!=|>=|<=|=|>|<'),
    ('op_aritmetico',  r'\+|-|\*|/'),
    ('[',              r'\['),
    (']',              r'\]'),
    ('(',              r'\('),
    (')',              r'\)'),
    (';',              r';'),
    (',',              r','),
    ('id',             r'[A-Za-z][A-Za-z0-9_]*'),
    ('nova_linha',     r'\n'),
    ('espaco',         r'[ \t\r]+'),
    ('erro',           r'.'),
]

# Monta a regex nomeando os grupos com índices internos seguros
regex_tokens = '|'.join(
    f'(?P<g{i}>{padrao})' for i, (_, padrao) in enumerate(especificacao_tokens)
)

def analisar_lexico(codigo):
    tokens = []
    erros = []
    linha = 1

    for correspondencia in re.finditer(regex_tokens, codigo):
        # Descobre qual regra casou a partir do índice do grupo
        indice = int(correspondencia.lastgroup[1:])
        tipo, _ = especificacao_tokens[indice]
        valor = correspondencia.group()

        coluna = correspondencia.start() - codigo.rfind('\n', 0, correspondencia.start())

        # Se for um ID, mas estiver no grupo de palavras reservadas, o tipo vira a própria palavra
        if tipo == 'id' and valor in palavras_reservadas:
            tipo = valor

        elif tipo == 'nova_linha':
            linha += 1
            continue

        elif tipo == 'espaco' or tipo == 'comentario':
            continue

        elif tipo == 'erro':
            erros.append(
                f"Erro Léxico: '{valor}' na linha {linha}, coluna {coluna}"
            )
            continue

        tokens.append((tipo, valor, linha, coluna))

    return tokens, erros


def principal():
    if len(sys.argv) < 2:
        print("Uso: python analisar_lexico.py <nome_do_arquivo>")
        sys.exit(1)

    nome_arquivo = sys.argv[1]

    try:
        with open(nome_arquivo, 'r', encoding='utf-8') as arquivo:
            entrada = arquivo.read()
    except FileNotFoundError:
        print(f"Erro: arquivo '{nome_arquivo}' não encontrado")
        sys.exit(1)

    tokens, erros = analisar_lexico(entrada)

    if erros:
        for erro in erros:
            print(erro)

    for token in tokens:
        print(token)


if __name__ == "__main__":
    principal()