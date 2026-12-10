from tabela_simbolos import TabelaSimbolos
from gerador_codigo import GeradorCodigo


class ErroSintaticoException(Exception):
    pass


class AnalisadorSemantico:
    """
    Analisador sintático LL(1) estendido com verificação semântica
    e geração de código de três endereços (tradução dirigida pela sintaxe).
    """

    TIPOS_NUMERICOS = {'int', 'real'}
    TIPOS_VALIDOS = {'int', 'real', 'bool', 'str'}

    def __init__(self, tokens):
        self.tokens = tokens
        self.posicao = 0
        self.token_atual = self.tokens[self.posicao] if self.tokens else None
        self.erros_sintaticos = []
        self.erros_semanticos = []
        self.tabela = TabelaSimbolos()
        self.gerador = GeradorCodigo()
        self.pilha_blocos = []

    # --- Utilitários de tokens ---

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
            self.token_atual = (
                'FIM_ARQUIVO', 'FIM_ARQUIVO',
                self.linha_token(), self.coluna_token()
            )
        return self.token_atual

    def erro_sintatico(self, tipos_esperados):
        esperado = " ou ".join(tipos_esperados)
        mensagem = (
            f"Erro Sintatico na linha {self.linha_token()}, "
            f"coluna {self.coluna_token()}: Esperado '{esperado}', "
            f"mas encontrou '{self.valor_token()}'"
        )
        self.erros_sintaticos.append(mensagem)
        raise ErroSintaticoException(mensagem)

    def erro_semantico(self, mensagem, linha=None, coluna=None):
        linha = self.linha_token() if linha is None else linha
        coluna = self.coluna_token() if coluna is None else coluna
        texto = f"Erro Semantico na linha {linha}, coluna {coluna}: {mensagem}"
        self.erros_semanticos.append(texto)

    def combina(self, tipo_esperado):
        if self.tipo_token() == tipo_esperado:
            token = self.token_atual
            self.avanca()
            return token
        self.erro_sintatico([tipo_esperado])
        return None

    def analisar(self):
        self.programa()
        return (
            len(self.erros_sintaticos) == 0
            and len(self.erros_semanticos) == 0
        )

    # --- Compatibilidade e conversão de tipos ---

    def tipos_compativeis_atribuicao(self, tipo_destino, tipo_fonte):
        if tipo_destino is None or tipo_fonte is None:
            return False
        if tipo_destino == tipo_fonte:
            return True
        # Conversão implícita de expansão: int -> real
        if tipo_destino == 'real' and tipo_fonte == 'int':
            return True
        return False

    def tipo_resultado_aritmetico(self, t1, t2, linha, coluna, operador):
        if t1 is None or t2 is None:
            return None
        if t1 not in self.TIPOS_NUMERICOS or t2 not in self.TIPOS_NUMERICOS:
            self.erro_semantico(
                f"Operador '{operador}' exige operandos int ou real, "
                f"recebeu '{t1}' e '{t2}'",
                linha, coluna
            )
            return None
        if t1 == t2:
            return t1
        # Expansão int/real -> real (gera inttoreal no código)
        return 'real'

    def garantir_tipo(self, endereco, tipo_atual, tipo_desejado):
        """Gera conversão se necessário; retorna (endereco, tipo)."""
        if tipo_atual is None or tipo_desejado is None:
            return endereco, tipo_atual
        if tipo_atual == tipo_desejado:
            return endereco, tipo_atual
        if tipo_atual == 'int' and tipo_desejado == 'real':
            temp = self.gerador.novo_temp()
            self.gerador.conversao(temp, 'inttoreal', endereco)
            return temp, 'real'
        return endereco, tipo_atual

    # --- Programa e comandos ---

    def programa(self):
        self.lista_comandos()
        if self.tipo_token() != 'FIM_ARQUIVO':
            try:
                self.erro_sintatico(['FIM_ARQUIVO'])
            except ErroSintaticoException:
                pass

    def lista_comandos(self, dentro_de_bloco=False):
        primeiros = {
            'int', 'real', 'bool', 'str', 'id',
            'if', 'while', 'for', 'print', 'read'
        }
        while self.tipo_token() in primeiros:
            try:
                self.comando()
            except ErroSintaticoException:
                self._sincronizar()

    def _sincronizar(self):
        sincronizacao = {
            'int', 'real', 'bool', 'str', 'id',
            'if', 'while', 'for', 'print', 'read',
            ']', 'FIM_ARQUIVO'
        }
        while self.tipo_token() not in sincronizacao and self.tipo_token() is not None:
            self.avanca()

    def comando(self):
        t = self.tipo_token()
        if t in {'int', 'real', 'bool', 'str'}:
            self.declaracao()
            self.combina(';')
        elif t == 'id':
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
            self.erro_sintatico([
                'int', 'real', 'bool', 'str', 'id',
                'if', 'while', 'for', 'print', 'read'
            ])

    def tipo(self):
        if self.tipo_token() in {'int', 'real', 'bool', 'str'}:
            nome = self.tipo_token()
            self.avanca()
            return nome
        self.erro_sintatico(['int', 'real', 'bool', 'str'])
        return None

    def declaracao(self):
        tipo_var = self.tipo()
        token_id = self.combina('id')
        nome = token_id[1]
        linha, coluna = token_id[2], token_id[3]

        ok, existente = self.tabela.declarar(
            nome, tipo_var, linha, coluna, inicializado=False
        )
        if not ok:
            self.erro_semantico(
                f"Variavel '{nome}' ja declarada neste escopo "
                f"(linha {existente.linha})",
                linha, coluna
            )

        if self.tipo_token() == '<-':
            self.avanca()
            end_expr, tipo_expr = self.expressao()
            if tipo_expr is not None and tipo_var is not None:
                if not self.tipos_compativeis_atribuicao(tipo_var, tipo_expr):
                    self.erro_semantico(
                        f"Incompatibilidade de tipos na inicializacao de "
                        f"'{nome}': esperado '{tipo_var}', recebeu '{tipo_expr}'",
                        linha, coluna
                    )
                else:
                    end_conv, _ = self.garantir_tipo(end_expr, tipo_expr, tipo_var)
                    self.gerador.atribuicao(nome, end_conv)
                    simbolo = self.tabela.buscar(nome)
                    if simbolo:
                        simbolo.inicializado = True

    def atribuicao(self):
        token_id = self.combina('id')
        nome = token_id[1]
        linha, coluna = token_id[2], token_id[3]

        simbolo = self.tabela.buscar(nome)
        if simbolo is None:
            self.erro_semantico(
                f"Variavel '{nome}' nao declarada", linha, coluna
            )
            tipo_destino = None
        else:
            tipo_destino = simbolo.tipo
            simbolo.utilizado = True

        if self.tipo_token() != '<-' and self.valor_token() in {
            '=', '!=', '>', '<', '>=', '<='
        }:
            self.erro_sintatico(['<-'])

        self.combina('<-')
        end_expr, tipo_expr = self.expressao()

        if simbolo is not None and tipo_expr is not None:
            if not self.tipos_compativeis_atribuicao(tipo_destino, tipo_expr):
                self.erro_semantico(
                    f"Incompatibilidade de tipos na atribuicao a '{nome}': "
                    f"esperado '{tipo_destino}', recebeu '{tipo_expr}'",
                    linha, coluna
                )
            else:
                end_conv, _ = self.garantir_tipo(end_expr, tipo_expr, tipo_destino)
                self.gerador.atribuicao(nome, end_conv)
                simbolo.inicializado = True
        elif simbolo is not None and end_expr is not None:
            self.gerador.atribuicao(nome, end_expr)

    def bloco(self):
        self.combina('[')
        self.tabela.entrar_escopo()
        self.pilha_blocos.append((self.linha_token(), self.coluna_token()))
        self.lista_comandos(dentro_de_bloco=True)
        self.combina(']')
        self.tabela.sair_escopo()
        if self.pilha_blocos:
            self.pilha_blocos.pop()

    def comando_if(self):
        self.combina('if')
        self.combina('(')
        end_cond, tipo_cond = self.expressao_logica()
        self.combina(')')

        if tipo_cond is not None and tipo_cond != 'bool':
            self.erro_semantico(
                f"Condicao do 'if' deve ser bool, recebeu '{tipo_cond}'"
            )

        rotulo_else = self.gerador.novo_rotulo()

        self.gerador.if_false_goto(end_cond, rotulo_else)
        self.bloco()

        if self.tipo_token() == 'else':
            rotulo_fim = self.gerador.novo_rotulo()
            self.gerador.goto(rotulo_fim)
            self.gerador.emitir_rotulo(rotulo_else)
            self.avanca()
            self.bloco()
            self.gerador.emitir_rotulo(rotulo_fim)
        else:
            self.gerador.emitir_rotulo(rotulo_else)

    def comando_while(self):
        self.combina('while')
        rotulo_inicio = self.gerador.novo_rotulo()
        rotulo_fim = self.gerador.novo_rotulo()

        self.gerador.emitir_rotulo(rotulo_inicio)
        self.combina('(')
        end_cond, tipo_cond = self.expressao_logica()
        self.combina(')')

        if tipo_cond is not None and tipo_cond != 'bool':
            self.erro_semantico(
                f"Condicao do 'while' deve ser bool, recebeu '{tipo_cond}'"
            )

        self.gerador.if_false_goto(end_cond, rotulo_fim)
        self.bloco()
        self.gerador.goto(rotulo_inicio)
        self.gerador.emitir_rotulo(rotulo_fim)

    def comando_for(self):
        self.combina('for')
        self.combina('(')
        token_id = self.combina('id')
        nome = token_id[1]
        linha, coluna = token_id[2], token_id[3]

        simbolo = self.tabela.buscar(nome)
        if simbolo is None:
            self.tabela.declarar(nome, 'int', linha, coluna, inicializado=True)
            simbolo = self.tabela.buscar(nome)
        elif simbolo.tipo != 'int':
            self.erro_semantico(
                f"Variavel de controle do 'for' deve ser int, "
                f"'{nome}' e '{simbolo.tipo}'",
                linha, coluna
            )
        else:
            simbolo.utilizado = True
            simbolo.inicializado = True

        self.combina(',')
        end_inf, tipo_inf = self.expressao_aritmetica()
        self.combina('..')
        end_sup, tipo_sup = self.expressao_aritmetica()

        if tipo_inf is not None and tipo_inf != 'int':
            self.erro_semantico(
                f"Limite inferior do 'for' deve ser int, recebeu '{tipo_inf}'"
            )
        if tipo_sup is not None and tipo_sup != 'int':
            self.erro_semantico(
                f"Limite superior do 'for' deve ser int, recebeu '{tipo_sup}'"
            )

        end_passo = '1'
        if self.tipo_token() == ',':
            self.avanca()
            end_passo, tipo_passo = self.expressao_aritmetica()
            if tipo_passo is not None and tipo_passo != 'int':
                self.erro_semantico(
                    f"Passo do 'for' deve ser int, recebeu '{tipo_passo}'"
                )
            # Verificação estática quando o passo é literal
            if (
                isinstance(end_passo, str)
                and end_passo.isdigit()
                and int(end_passo) <= 0
            ):
                self.erro_semantico(
                    "Passo do 'for' deve ser maior que 0"
                )

        self.combina(')')

        self.gerador.atribuicao(nome, end_inf)

        rotulo_inicio = self.gerador.novo_rotulo()
        rotulo_corpo = self.gerador.novo_rotulo()
        rotulo_fim = self.gerador.novo_rotulo()
        rotulo_inc = self.gerador.novo_rotulo()
        rotulo_dec = self.gerador.novo_rotulo()

        self.gerador.emitir_rotulo(rotulo_inicio)

        # Decide direção e condição de parada
        self.gerador.if_rel_goto(end_inf, '<', end_sup, rotulo_inc)
        self.gerador.if_rel_goto(end_inf, '>', end_sup, rotulo_dec)
    
        self.gerador.if_rel_goto(nome, '==', end_inf, rotulo_corpo)
        self.gerador.goto(rotulo_fim)

        self.gerador.emitir_rotulo(rotulo_inc)
        self.gerador.if_rel_goto(nome, '<=', end_sup, rotulo_corpo)
        self.gerador.goto(rotulo_fim)

        self.gerador.emitir_rotulo(rotulo_dec)
        self.gerador.if_rel_goto(nome, '>=', end_sup, rotulo_corpo)
        self.gerador.goto(rotulo_fim)

        self.gerador.emitir_rotulo(rotulo_corpo)
        self.bloco()

        # Atualiza variável de controle conforme direção
        rotulo_apos_inc = self.gerador.novo_rotulo()
        rotulo_apos_dec = self.gerador.novo_rotulo()
        self.gerador.if_rel_goto(end_inf, '<', end_sup, rotulo_apos_inc)
        self.gerador.if_rel_goto(end_inf, '>', end_sup, rotulo_apos_dec)

        self.gerador.goto(rotulo_fim)

        self.gerador.emitir_rotulo(rotulo_apos_inc)
        temp = self.gerador.novo_temp()
        self.gerador.binaria(temp, nome, '+', end_passo)
        self.gerador.atribuicao(nome, temp)
        self.gerador.goto(rotulo_inicio)

        self.gerador.emitir_rotulo(rotulo_apos_dec)
        temp = self.gerador.novo_temp()
        self.gerador.binaria(temp, nome, '-', end_passo)
        self.gerador.atribuicao(nome, temp)
        self.gerador.goto(rotulo_inicio)

        self.gerador.emitir_rotulo(rotulo_fim)

    def comando_print(self):
        self.combina('print')
        end_expr, _tipo = self.expressao()
        if end_expr is not None:
            self.gerador.print_(end_expr)

    def comando_read(self):
        self.combina('read')
        token_id = self.combina('id')
        nome = token_id[1]
        linha, coluna = token_id[2], token_id[3]
        simbolo = self.tabela.buscar(nome)
        if simbolo is None:
            self.erro_semantico(
                f"Variavel '{nome}' nao declarada", linha, coluna
            )
        else:
            simbolo.utilizado = True
            simbolo.inicializado = True
            self.gerador.read_(nome)

    # --- Expressões ---

    def expressao(self):
        t = self.tipo_token()
        if t == 'texto':
            valor = self.valor_token()
            self.avanca()
            return valor, 'str'
        if t in {'true', 'false'}:
            valor = '1' if t == 'true' else '0'
            self.avanca()
            temp = self.gerador.novo_temp()
            self.gerador.atribuicao(temp, valor)
            return temp, 'bool'
        return self.expressao_logica()

    def expressao_logica(self):
        end, tipo = self.termo_logico()
        while self.tipo_token() == 'OR':
            linha, coluna = self.linha_token(), self.coluna_token()
            self.avanca()
            end2, tipo2 = self.termo_logico()
            if tipo is not None and tipo != 'bool':
                self.erro_semantico(
                    f"Operador 'OR' exige bool a esquerda, recebeu '{tipo}'",
                    linha, coluna
                )
            if tipo2 is not None and tipo2 != 'bool':
                self.erro_semantico(
                    f"Operador 'OR' exige bool a direita, recebeu '{tipo2}'",
                    linha, coluna
                )
            temp = self.gerador.novo_temp()
            self.gerador.binaria(temp, end, '||', end2)
            end, tipo = temp, 'bool'
        return end, tipo

    def termo_logico(self):
        end, tipo = self.fator_logico()
        while self.tipo_token() == 'AND':
            linha, coluna = self.linha_token(), self.coluna_token()
            self.avanca()
            end2, tipo2 = self.fator_logico()
            if tipo is not None and tipo != 'bool':
                self.erro_semantico(
                    f"Operador 'AND' exige bool a esquerda, recebeu '{tipo}'",
                    linha, coluna
                )
            if tipo2 is not None and tipo2 != 'bool':
                self.erro_semantico(
                    f"Operador 'AND' exige bool a direita, recebeu '{tipo2}'",
                    linha, coluna
                )
            temp = self.gerador.novo_temp()
            self.gerador.binaria(temp, end, '&&', end2)
            end, tipo = temp, 'bool'
        return end, tipo

    def fator_logico(self):
        return self.expressao_relacional()

    def expressao_relacional(self):
        end, tipo = self.expressao_aritmetica()
        if self.valor_token() in {'=', '!=', '>', '<', '>=', '<='}:
            op = self.valor_token()
            # No TAC usamos == para igualdade (anexo)
            op_tac = '==' if op == '=' else op
            linha, coluna = self.linha_token(), self.coluna_token()
            self.avanca()
            end2, tipo2 = self.expressao_aritmetica()

            if tipo is not None and tipo not in self.TIPOS_NUMERICOS:
                self.erro_semantico(
                    f"Operador relacional '{op}' exige int ou real a esquerda, "
                    f"recebeu '{tipo}'",
                    linha, coluna
                )
            if tipo2 is not None and tipo2 not in self.TIPOS_NUMERICOS:
                self.erro_semantico(
                    f"Operador relacional '{op}' exige int ou real a direita, "
                    f"recebeu '{tipo2}'",
                    linha, coluna
                )

            # Uniformiza para real se misturar int/real
            if tipo == 'int' and tipo2 == 'real':
                end, tipo = self.garantir_tipo(end, 'int', 'real')
            elif tipo == 'real' and tipo2 == 'int':
                end2, tipo2 = self.garantir_tipo(end2, 'int', 'real')

            temp = self.gerador.novo_temp()
            rotulo_true = self.gerador.novo_rotulo()
            rotulo_fim = self.gerador.novo_rotulo()
            self.gerador.if_rel_goto(end, op_tac, end2, rotulo_true)
            self.gerador.atribuicao(temp, '0')
            self.gerador.goto(rotulo_fim)
            self.gerador.emitir_rotulo(rotulo_true)
            self.gerador.atribuicao(temp, '1')
            self.gerador.emitir_rotulo(rotulo_fim)
            return temp, 'bool'
        return end, tipo

    def expressao_aritmetica(self):
        end, tipo = self.termo_aritmetico()
        while (
            self.tipo_token() == 'op_aritmetico'
            and self.valor_token() in {'+', '-'}
        ):
            op = self.valor_token()
            linha, coluna = self.linha_token(), self.coluna_token()
            self.avanca()
            end2, tipo2 = self.termo_aritmetico()
            tipo_res = self.tipo_resultado_aritmetico(
                tipo, tipo2, linha, coluna, op
            )
            if tipo_res == 'real':
                end, _ = self.garantir_tipo(end, tipo, 'real')
                end2, _ = self.garantir_tipo(end2, tipo2, 'real')
            temp = self.gerador.novo_temp()
            self.gerador.binaria(temp, end, op, end2)
            end, tipo = temp, tipo_res
        return end, tipo

    def termo_aritmetico(self):
        end, tipo = self.fator_aritmetico()
        while (
            self.tipo_token() == 'op_aritmetico'
            and self.valor_token() in {'*', '/'}
        ):
            op = self.valor_token()
            linha, coluna = self.linha_token(), self.coluna_token()
            self.avanca()
            # Gramática: * e / operam sobre fator_base (sem unário)
            end2, tipo2 = self.fator_base()
            tipo_res = self.tipo_resultado_aritmetico(
                tipo, tipo2, linha, coluna, op
            )
            if tipo_res == 'real':
                end, _ = self.garantir_tipo(end, tipo, 'real')
                end2, _ = self.garantir_tipo(end2, tipo2, 'real')
            temp = self.gerador.novo_temp()
            self.gerador.binaria(temp, end, op, end2)
            end, tipo = temp, tipo_res
        return end, tipo

    def fator_aritmetico(self):
        if (
            self.tipo_token() == 'op_aritmetico'
            and self.valor_token() in {'+', '-'}
        ):
            op = self.valor_token()
            linha, coluna = self.linha_token(), self.coluna_token()
            self.avanca()
            end, tipo = self.fator_base()
            if tipo is not None and tipo not in self.TIPOS_NUMERICOS:
                self.erro_semantico(
                    f"Operador unario '{op}' exige int ou real, "
                    f"recebeu '{tipo}'",
                    linha, coluna
                )
            if op == '+':
                return end, tipo
            temp = self.gerador.novo_temp()
            self.gerador.unaria(temp, '-', end)
            return temp, tipo
        return self.fator_base()

    def fator_base(self):
        t = self.tipo_token()
        if t == 'id':
            token = self.token_atual
            nome = token[1]
            linha, coluna = token[2], token[3]
            self.avanca()
            simbolo = self.tabela.buscar(nome)
            if simbolo is None:
                self.erro_semantico(
                    f"Variavel '{nome}' nao declarada", linha, coluna
                )
                return nome, None
            simbolo.utilizado = True
            if not simbolo.inicializado:
                self.erro_semantico(
                    f"Variavel '{nome}' usada sem inicializacao",
                    linha, coluna
                )
            return nome, simbolo.tipo
        if t == 'natural':
            valor = self.valor_token()
            self.avanca()
            return valor, 'int'
        if t == 'numero_real':
            valor = self.valor_token()
            self.avanca()
            return valor, 'real'
        if t == '(':
            self.avanca()
            end, tipo = self.expressao()
            self.combina(')')
            return end, tipo
        self.erro_sintatico(['id', 'natural', 'numero_real', '('])
        return None, None
