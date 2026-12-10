import sys
from pathlib import Path

from analisador_lexico import analisar_lexico
from analisador_semantico import AnalisadorSemantico

RAIZ_PROJETO = Path(__file__).resolve().parent.parent
DIR_TESTES = RAIZ_PROJETO / "testes"
DIR_RESULTADOS = RAIZ_PROJETO / "resultados"


def compilar(codigo):
    linhas = []
    tokens, erros_lexicos = analisar_lexico(codigo)

    if erros_lexicos:
        linhas.append("--- ERROS LEXICOS ---")
        linhas.extend(erros_lexicos)
        return False, "\n".join(linhas)

    analisador = AnalisadorSemantico(tokens)
    ok = analisador.analisar()

    if analisador.erros_sintaticos:
        linhas.append("--- ERROS SINTATICOS ---")
        linhas.extend(analisador.erros_sintaticos)

    if analisador.erros_semanticos:
        linhas.append("--- ERROS SEMANTICOS ---")
        linhas.extend(analisador.erros_semanticos)

    tac = analisador.gerador.obter_codigo()

    if ok:
        linhas.append("Compilacao concluida com sucesso!")
        if tac:
            linhas.append("")
            linhas.append("--- CODIGO DE TRES ENDERECOS ---")
            linhas.append(tac)
        return True, "\n".join(linhas)

    linhas.append("")
    linhas.append(
        f"Compilacao concluida com "
        f"{len(analisador.erros_sintaticos)} erro(s) sintatico(s) e "
        f"{len(analisador.erros_semanticos)} erro(s) semantico(s)."
    )
    if tac:
        linhas.append("")
        linhas.append("--- CODIGO DE TRES ENDERECOS (parcial) ---")
        linhas.append(tac)
    return False, "\n".join(linhas)


def garantir_pasta_resultados():
    DIR_RESULTADOS.mkdir(parents=True, exist_ok=True)


def caminho_saida(arquivo_gambi):
    return DIR_RESULTADOS / f"{Path(arquivo_gambi).stem}.txt"


def processar_arquivo(caminho, salvar=True, ecoar=True):
    caminho = Path(caminho)
    try:
        codigo = caminho.read_text(encoding="utf-8")
    except FileNotFoundError:
        msg = f"Erro: arquivo '{caminho}' nao encontrado"
        if ecoar:
            print(msg)
        return False, msg

    ok, texto = compilar(codigo)

    if salvar:
        garantir_pasta_resultados()
        saida = caminho_saida(caminho)
        saida.write_text(texto + "\n", encoding="utf-8")
        if ecoar:
            print(f"[{'OK' if ok else 'ERRO'}] {caminho.name} -> {saida.relative_to(RAIZ_PROJETO)}")

    if ecoar and not salvar:
        print(texto)

    return ok, texto


def listar_testes():
    if not DIR_TESTES.is_dir():
        return []
    return sorted(DIR_TESTES.glob("*.gambi"))


def processar_todos(ecoar=True):
    testes = listar_testes()
    if not testes:
        print(f"Nenhum arquivo .gambi em '{DIR_TESTES}'")
        return False

    garantir_pasta_resultados()
    if ecoar:
        print(f"Executando {len(testes)} teste(s) de '{DIR_TESTES.name}/'")
        print(f"Saidas em '{DIR_RESULTADOS.name}/'\n")

    sucesso = 0
    com_erro = 0
    for teste in testes:
        ok, _ = processar_arquivo(teste, salvar=True, ecoar=ecoar)
        if ok:
            sucesso += 1
        else:
            com_erro += 1

    if ecoar:
        print(
            f"\nResumo: {sucesso} compilacao(oes) OK, "
            f"{com_erro} com erro(s) reportado(s), "
            f"{len(testes)} arquivo(s) .txt em resultados/"
        )
    return True


def imprimir_uso():
    print("Uso:")
    print("  python compilador.py              # todos os testes/ -> resultados/*.txt")
    print("  python compilador.py --todos      # idem")
    print("  python compilador.py <arquivo.gambi>  # um arquivo -> resultados/<nome>.txt")
    print("  python compilador.py --stdout <arquivo.gambi>  # so imprime, nao grava")


def principal():
    args = sys.argv[1:]

    if not args or args[0] in ("--todos", "-a", "--all"):
        ok = processar_todos(ecoar=True)
        sys.exit(0 if ok else 1)

    if args[0] in ("-h", "--help"):
        imprimir_uso()
        sys.exit(0)

    if args[0] == "--stdout":
        if len(args) < 2:
            imprimir_uso()
            sys.exit(1)
        ok, texto = processar_arquivo(args[1], salvar=False, ecoar=False)
        print(texto)
        sys.exit(0 if ok else 1)

    caminho = Path(args[0])
    if not caminho.is_file() and not caminho.is_absolute():
        candidato = DIR_TESTES / caminho.name
        if candidato.is_file():
            caminho = candidato

    ok, texto = processar_arquivo(caminho, salvar=True, ecoar=True)
    print()
    print(texto)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    principal()
