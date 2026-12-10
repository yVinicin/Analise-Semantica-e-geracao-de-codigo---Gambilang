# 🧠 Análise Semântica e Geração de Código — GambiLang

> 3º Trabalho de Compiladores: análise semântica e geração de código de três endereços para a linguagem **GambiLang**.

![Badge Language](https://img.shields.io/badge/Language-Python-3776AB?logo=python&logoColor=white)
![Badge Topic](https://img.shields.io/badge/Topic-Compiladores-orange)
![Badge Academic](https://img.shields.io/badge/Type-Academic%20Project-blue)

## 📖 Sobre o Projeto

Este repositório contém a terceira e última etapa do compilador da linguagem **GambiLang**, que une as fases anteriores:

1. 🔤 [**Análise Léxica**](https://github.com/yVinicin/Analisador-Lexico---GambiLang): converte o código-fonte (`.gambi`) em tokens.
2. 🌳 [**Análise Sintática**](https://github.com/yVinicin/Analisador-Sintatico---GambiLang): valida a estrutura do código segundo a gramática LL(1).
3. 🧠 **Análise Semântica e Geração de Código** *(este repositório)*: verifica as regras semânticas da linguagem e gera código intermediário de **três endereços**.

As regras semânticas verificadas estão descritas em `Especificacao dos Aspectos Semanticos.pdf`, e o formato do código intermediário gerado está em `codigo_tres_enderecos.pdf`.

### O que é código de três endereços?

É uma representação intermediária em que cada instrução tem no máximo três operandos (dois operandos e um resultado), por exemplo:

```
t1 = a + b
t2 = t1 * c
x  = t2
```

Esse formato simplifica a tradução posterior para código de máquina e facilita otimizações.

## 📂 Estrutura do Projeto

```bash
Analise-Semantica-e-geracao-de-codigo---Gambilang/
├── src/                                          # Código-fonte do analisador semântico e gerador de código
├── testes/                                       # Programas de teste em GambiLang (.gambi)
├── resultados/                                   # Saídas geradas (código de três endereços, erros semânticos)
├── Especificacao dos Aspectos Semanticos.pdf     # Regras semânticas da linguagem
├── codigo_tres_enderecos.pdf                     # Especificação do código de três endereços
├── trabalho_parte3.pdf                           # Enunciado da 3ª parte do trabalho
└── README.md                                     # Esta documentação
```

## 🚀 Como Executar

**Pré-requisito:** Python 3 instalado.

1.  **Clone o repositório:**
    ```bash
    git clone https://github.com/yVinicin/Analise-Semantica-e-geracao-de-codigo---Gambilang.git
    cd Analise-Semantica-e-geracao-de-codigo---Gambilang
    ```

2.  **Execute o compilador** passando um arquivo-fonte em GambiLang (`.gambi`) como argumento:
    ```bash
    python3 src/semantico.py testes/<nome_arquivo>.gambi
    ```

    *(Ajuste o nome do script conforme o conteúdo real da pasta `src/`.)*

### 📤 Saída

* **Erros semânticos**, caso o programa viole alguma regra da linguagem (ex.: variável não declarada, incompatibilidade de tipos), com a posição do erro;
* **Código de três endereços**, caso o programa seja semanticamente válido, salvo na pasta `resultados/`.

## 🧩 Sobre a GambiLang

A GambiLang é a linguagem de programação criada como parte destes trabalhos acadêmicos. A definição léxica, a gramática e as regras semânticas estão documentadas nos PDFs de cada repositório.
