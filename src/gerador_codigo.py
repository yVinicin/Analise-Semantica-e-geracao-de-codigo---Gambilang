class GeradorCodigo:
    """Gera código de três endereços (TAC)."""

    def __init__(self):
        self.instrucoes = []
        self.contador_temp = 0
        self.contador_rotulo = 0

    def novo_temp(self):
        self.contador_temp += 1
        return f"t{self.contador_temp}"

    def novo_rotulo(self):
        self.contador_rotulo += 1
        return f"L{self.contador_rotulo}"

    def emitir(self, instrucao):
        self.instrucoes.append(instrucao)

    def emitir_rotulo(self, rotulo):
        self.instrucoes.append(f"{rotulo}:")

    def atribuicao(self, destino, fonte):
        self.emitir(f"{destino} = {fonte}")

    def binaria(self, destino, esq, op, dir_):
        self.emitir(f"{destino} = {esq} {op} {dir_}")

    def unaria(self, destino, op, fonte):
        self.emitir(f"{destino} = {op}{fonte}")

    def conversao(self, destino, funcao, fonte):
        self.emitir(f"{destino} = {funcao}({fonte})")

    def goto(self, rotulo):
        self.emitir(f"goto {rotulo}")

    def if_goto(self, condicao, rotulo):
        self.emitir(f"if {condicao} goto {rotulo}")

    def if_false_goto(self, condicao, rotulo):
        self.emitir(f"ifFalse {condicao} goto {rotulo}")

    def if_rel_goto(self, esq, op, dir_, rotulo):
        self.emitir(f"if {esq} {op} {dir_} goto {rotulo}")

    def print_(self, endereco):
        self.emitir(f"print {endereco}")

    def read_(self, endereco):
        self.emitir(f"read {endereco}")

    def obter_codigo(self):
        return "\n".join(self.instrucoes)

    def limpar(self):
        self.instrucoes = []
        self.contador_temp = 0
        self.contador_rotulo = 0
