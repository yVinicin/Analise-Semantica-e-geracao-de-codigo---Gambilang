class Simbolo:
    def __init__(self, nome, tipo, linha, coluna, inicializado=False):
        self.nome = nome
        self.tipo = tipo
        self.linha = linha
        self.coluna = coluna
        self.inicializado = inicializado
        self.utilizado = False


class TabelaSimbolos:
    def __init__(self):
        self.escopos = [{}]

    def entrar_escopo(self):
        self.escopos.append({})

    def sair_escopo(self):
        if len(self.escopos) > 1:
            self.escopos.pop()

    def declarar(self, nome, tipo, linha, coluna, inicializado=False):
        escopo_atual = self.escopos[-1]
        if nome in escopo_atual:
            return False, escopo_atual[nome]
        escopo_atual[nome] = Simbolo(nome, tipo, linha, coluna, inicializado)
        return True, escopo_atual[nome]

    def buscar(self, nome):
        for escopo in reversed(self.escopos):
            if nome in escopo:
                return escopo[nome]
        return None

    def existe_no_escopo_atual(self, nome):
        return nome in self.escopos[-1]

    def profundidade(self):
        return len(self.escopos)
