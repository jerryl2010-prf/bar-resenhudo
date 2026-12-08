# Bar Resenhudo

Aplicativo de estudo que simula o atendimento de um bar. A pessoa escolhe
bebidas e drinks, monta um pedido e pode registrar uma nota fiscal simulada.
Os dados são guardados em SQLite.

## O que o aplicativo faz

- Mostra uma lista de bebidas e drinks, com busca e filtros.
- Permite escolher a quantidade e acompanhar o total do pedido.
- Registra clientes e consulta notas fiscais simuladas.
- Permite cadastrar e editar produtos pela área do gerente.
- Também pode ser usado por um menu de terminal.

## Como executar

Na pasta do projeto, instale os requerimentos:

```bash
python -m pip install -r requirements.txt
python main.py
```

Para abrir a alternativa de terminal:

```bash
python main.py --terminal
```

A senha do gerente é '111111'

## Estrutura

```text
bar-resenhudo/
├── main.py                 # Entrada do programa
├── requirements.txt        # Requerimentos para o funcionamento
├── bar_bebidas.db          # Banco de dados
├── database/               # A parte envolvendo o SQLite
├── models/                 # Entrada dos dados
├── repositories/           # Consultas SQL e gravações
├── services/               # Regras do aplicativo
├── interfaces/             # Interface gráfica
└── docs/                   # Documentação do projeto
```

## Recursos

- Python
- SQLite
- Flet