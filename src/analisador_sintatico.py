import sys
from analisador_lexico import analisar_lexico

class ErroSintaticoException(Exception):
    pass

class AnalisadorSintatico:
    def __init__(self, tokens):
        self.tokens = tokens
        self.posicao = 0
        self.token_atual = self.tokens[self.posicao] if self.tokens else None
        self.erros = []
        self.prof_bloco = 0  # Profundidade de blocos '[' ... ']' abertos
        self.pilha_blocos = []  

    def tipo_token(self):
        return self.token_atual[0] if self.token_atual else None

    def valor_token(self):
        return self.token_atual[1] if self.token_atual else ""

    def linha_token(self):
        return self.token_atual[2] if self.token_atual else 0

    def coluna_token(self):
        return self.token_atual[3] if self.token_atual else 0

    def avanca(self):
        if self.posicao < len(self.tokens) - 1:
            self.posicao += 1
            self.token_atual = self.tokens[self.posicao]
        else:
            self.token_atual = ('FIM_ARQUIVO', 'FIM_ARQUIVO', self.linha_token(), self.coluna_token())
        return self.token_atual

    def erro(self, tipos_esperados):
        esperado = " ou ".join(tipos_esperados)
        mensagem = f"Erro Sintatico na linha {self.linha_token()}, coluna {self.coluna_token()}: Esperado '{esperado}', mas encontrou '{self.valor_token()}'"
        self.erros.append(mensagem)
        print(mensagem)

        raise ErroSintaticoException()

    def sincronizar_comando(self):
        sincronizacao = {
            'int', 'real', 'bool', 'str', 'id',
            'if', 'while', 'for', 'print', 'read',
            ']', 'FIM_ARQUIVO'
        }
        while self.tipo_token() not in sincronizacao and self.tipo_token() is not None:
            self.avanca()

    def combina(self, tipo_esperado):
        if self.tipo_token() == tipo_esperado:
            token = self.token_atual
            self.avanca()
            return token
        else:
            self.erro([tipo_esperado])
            return None

    def analisar(self):
        self.programa()
        if len(self.erros) == 0:
            print("\nAnalise sintatica concluida com sucesso!")
        else:
            print(f"\nAnalise sintatica concluida com {len(self.erros)} erro(s).")

    # --- REGRAS DE COMANDOS ---

    def programa(self):
        self.lista_comandos()
        if self.tipo_token() != 'FIM_ARQUIVO':
            try:
                self.erro(['FIM_ARQUIVO (Lixo de codigo detectado fora de estrutura)'])
            except ErroSintaticoException:
                self.avanca()
                self.sincronizar_comando()
                self.programa()

    def lista_comandos(self, dentro_de_bloco=False):
        primeiros_comando = {
            'int', 'real', 'bool', 'str', 'id',
            'if', 'while', 'for', 'print', 'read'
        }
        while True:
            while self.tipo_token() == 'else':
                mensagem = (f"Erro Sintatico na linha {self.linha_token()}, "
                            f"coluna {self.coluna_token()}: "
                            f"Esperado 'FIM_ARQUIVO (Lixo de codigo detectado "
                            f"fora de estrutura)', mas encontrou 'else'")
                self.erros.append(mensagem)
                print(mensagem)
                self.avanca()
                if self.tipo_token() == '[':
                    self.bloco_tolerante()
            if self.tipo_token() in primeiros_comando:
                try:
                    self.comando()
                except ErroSintaticoException:
                    self.sincronizar_comando()
                    self._pular_id_orfao(recuperando=False)
            elif not dentro_de_bloco and self.tipo_token() == ']':
                self.fecha_bloco()
            else:
                break

    def comando(self):
        t = self.tipo_token()
        if t in {'int', 'real', 'bool', 'str'}:
            self.declaracao()
            self.combina(';')
        elif t == 'id':
            proximo_ok = (self.posicao + 1 < len(self.tokens) and
                          self.tokens[self.posicao + 1][0] in
                          {'<-', 'op_relacional', 'natural', 'numero_real',
                           'texto', 'true', 'false', 'op_aritmetico', '('})
            if not proximo_ok:
                mensagem = (f"Erro Sintatico na linha {self.linha_token()}, "
                            f"coluna {self.coluna_token()}: "
                            f"Comando desconhecido '{self.valor_token()}'")
                self.erros.append(mensagem)
                print(mensagem)
                raise ErroSintaticoException()
            self.atribuicao()
            self.combina(';')
        elif t == 'if':
            self.comando_if()
        elif t == 'while':
            self.comando_while()
        elif t == 'for':
            self.comando_for()
        elif t == 'print':
            self.comando_print()
            self.combina(';')
        elif t == 'read':
            self.comando_read()
            self.combina(';')
        else:
            mensagem = (f"Erro Sintatico na linha {self.linha_token()}, "
                        f"coluna {self.coluna_token()}: "
                        f"Comando desconhecido '{self.valor_token()}'")
            self.erros.append(mensagem)
            print(mensagem)
            raise ErroSintaticoException()

    def tipo(self):
        if self.tipo_token() in {'int', 'real', 'bool', 'str'}:
            self.avanca()
        else:
            self.erro(['int', 'real', 'bool', 'str'])

    def declaracao(self):
        self.tipo()
        self.combina('id')
        if self.tipo_token() == '<-':
            self.avanca()
            self.expressao()

    def atribuicao(self):
        self.combina('id')
        if self.tipo_token() != '<-' and self.valor_token() in \
                {'=', '!=', '>', '<', '>=' , '<='}:
            esperado = '<- (atribuicao)'
            mensagem = (f"Erro Sintatico na linha {self.linha_token()}, "
                        f"coluna {self.coluna_token()}: Esperado '",
                        f"{esperado}', mas encontrou '{self.valor_token()}' "
                        f"(verificar se faltou o operador de atribuicao)")
            mensagem = mensagem[0] + mensagem[1]
            self.erros.append(mensagem)
            print(mensagem)
            raise ErroSintaticoException()
        self.combina('<-')
        self.expressao()

    def bloco(self):
        self.combina('[')
        self.prof_bloco += 1
        self.abre_bloco()
        try:
            self.lista_comandos(dentro_de_bloco=True)
        except ErroSintaticoException:
            if self.tipo_token() == ']':
                self.fecha_bloco(tolerante=True)
            raise
        self.fecha_bloco()

    def comando_if(self):
        self.combina('if')
        try:
            self.combina('(')
            self.expressao_logica()
            self.combina(')')
            self.bloco()
        except ErroSintaticoException:
            self.recuperar_comando_estruturado()
            if self.tipo_token() == 'else':
                self.avanca()
                self.bloco()
            return
        if self.tipo_token() == 'else':
            self.avanca()
            self.bloco()

    def comando_while(self):
        self.combina('while')
        try:
            self.combina('(')
            self.expressao_logica()
            self.combina(')')
            self.bloco()
        except ErroSintaticoException:
            self.recuperar_comando_estruturado()
            return

    def comando_for(self):
        self.combina('for')
        try:
            self.combina('(')
            self.combina('id')
            self.combina(',')
            self.expressao_aritmetica()
            self.combina('..')
            self.expressao_aritmetica()
            if self.tipo_token() == ',':
                self.avanca()
                self.expressao_aritmetica()
            self.combina(')')
            self.bloco()
        except ErroSintaticoException:
            self.recuperar_comando_estruturado()
            return

    def recuperar_comando_estruturado(self):
        self.sincronizar_com_fechamento()
        self._pular_id_orfao(recuperando=True)
        bloco_consumido = False
        if self.tipo_token() == '[':
            self.bloco_tolerante()
            bloco_consumido = True
        while self.tipo_token() == 'else':
            self.avanca()
            if not bloco_consumido:
                mensagem = (f"Erro Sintatico na linha {self.linha_token()}, "
                            f"coluna {self.coluna_token()}: "
                            f"Esperado 'FIM_ARQUIVO (Lixo de codigo detectado "
                            f"fora de estrutura)', mas encontrou 'else'")
                self.erros.append(mensagem)
                print(mensagem)
            if self.tipo_token() == '[':
                self.bloco_tolerante()
            bloco_consumido = True
    def sincronizar_com_fechamento(self):
        sincronizacao = {'[', ']', 'else', 'FIM_ARQUIVO'}
        while self.tipo_token() not in sincronizacao and self.tipo_token() is not None:
            self.avanca()

    def _pular_id_orfao(self, recuperando=False):
        while self.tipo_token() == 'id' and self.posicao + 1 < len(self.tokens):
            proximo_tipo = self.tokens[self.posicao + 1][0]
            if proximo_tipo == '<-':
                break
            if proximo_tipo == 'op_relacional' and not recuperando:
                break
            self.avanca()
            self.sincronizar_comando()
            if self.tipo_token() == '[':
                break

    def abre_bloco(self):
        self.pilha_blocos.append((self.linha_token(), self.coluna_token()))

    def fecha_bloco(self, tolerante=False):
        t = self.tipo_token()
        if t == ']':
            if self.pilha_blocos:
                self.pilha_blocos.pop()
            elif not tolerante:
                mensagem = (f"Erro Sintatico na linha {self.linha_token()}, "
                            f"coluna {self.coluna_token()}: "
                            f"Fechamento de bloco ']' sem abertura '[' "
                            f"correspondente")
                self.erros.append(mensagem)
                print(mensagem)
            self.avanca()
        elif self.pilha_blocos and not tolerante:
            mensagem = (f"Erro Sintatico na linha {self.linha_token()}, "
                        f"coluna {self.coluna_token()}: "
                        f"Esperado ']', mas encontrou "
                        f"'{self.valor_token()}'")
            self.erros.append(mensagem)
            print(mensagem)

    def bloco_tolerante(self):
        self.combina('[')
        self.prof_bloco += 1
        self.abre_bloco()
        try:
            self.lista_comandos(dentro_de_bloco=True)
        except ErroSintaticoException:
            if self.tipo_token() == ']':
                self.fecha_bloco(tolerante=True)
            return
        if self.tipo_token() == ']':
            self.fecha_bloco(tolerante=True)

    def comando_print(self):
        self.combina('print')
        self.expressao()

    def comando_read(self):
        self.combina('read')
        self.combina('id')

    # --- EXPRESSOES E PRECEDENCIA OTIMIZADAS ---

    def expressao(self):
        t = self.tipo_token()
        if t in {'texto', 'true', 'false'}:
            self.avanca()
        else:
            self.expressao_logica()

    def expressao_logica(self):
        self.termo_logico()
        while self.tipo_token() == 'OR':
            self.avanca()
            self.termo_logico()

    def termo_logico(self):
        self.fator_logico()
        while self.tipo_token() == 'AND':
            self.avanca()
            self.fator_logico()

    def fator_logico(self):
        self.expressao_relacional()

    def expressao_relacional(self):
        self.expressao_aritmetica()
        if self.valor_token() in {'=', '!=', '>', '<', '>=', '<='}:
            self.avanca()
            self.expressao_aritmetica()

    def expressao_aritmetica(self):
        self.termo_aritmetico()
        while self.tipo_token() == 'op_aritmetico' and self.valor_token() in {'+', '-'}:
            self.avanca()
            self.termo_aritmetico()

    def termo_aritmetico(self):
        self.fator_aritmetico()
        while self.tipo_token() == 'op_aritmetico' and self.valor_token() in {'*', '/'}:
            self.avanca()
            self.fator_base()
    def fator_aritmetico(self):
        if self.tipo_token() == 'op_aritmetico' and self.valor_token() in {'+', '-'}:
            self.avanca()
        self.fator_base()

    def fator_base(self):
        t = self.tipo_token()
        if t in {'id', 'natural', 'numero_real'}:
            self.avanca()
        elif t == '(':
            self.avanca()
            self.expressao()
            self.combina(')')
        else:
            self.erro(['id', 'natural', 'numero_real', '('])

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python t.py <nome_do_arquivo>")
        sys.exit(1)

    nome_arquivo = sys.argv[1]

    try:
        with open(nome_arquivo, 'r', encoding='utf-8') as arquivo:
            codigo = arquivo.read()
    except FileNotFoundError:
        print(f"Erro: arquivo '{nome_arquivo}' nao encontrado")
        sys.exit(1)

    # 1. Executa a Analise Lexica
    tokens, erros_lexicos = analisar_lexico(codigo)

    if erros_lexicos:
        print("--- ERROS LEXICOS ENCONTRADOS ---")
        for erro in erros_lexicos:
            print(erro)
        sys.exit(1)

    # 2. Executa a Analise Sintatica LL(1)
    analisador = AnalisadorSintatico(tokens)
    analisador.analisar()
