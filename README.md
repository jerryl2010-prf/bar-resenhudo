# Bar Resenhudo

Uma simulação de um bar onde pode ser feito o pedido de bebidas ou drinks, apenas de forma simulada. 

## Como Funciona?

O algoritmo em Python simula um bar, onde a venda de bebidas e drinks virtuais podem ser feitas, com o intuito de praticar conhecimentos em Python, SQLite e persistência de arquivos, utilizando um problema similar aos exercícios vistos em sala de aula.

## Tecnologias utilizadas

- Python
- SQLite
- Tkinter (incluído na maioria das instalações do Python)

## Funcionalidades

- Menu usuário.
- Menu gerente.
- Catálogo de bebidas e drinks com preços, ingredientes e quantidade de pedidos.
- Carrinho de pedidos simulados com cálculo do total.
- Busca por tipo e ingrediente.
- Cadastro de bebidas, cadastro e edição de drinks, e restauração dos dados iniciais.
- Interface gráfica e alternativa de terminal.

## Estrutura do projeto

- `main.py`: inicialização e menus da versão de terminal.
- `interface_grafica.py`: interface gráfica Tkinter.
- `bebidas_dao.py`: operações de cadastro, consulta e pedidos.
- `database.py`: criação e manutenção do banco SQLite.

## Como executar

Execute na pasta do projeto:

```bash
python main.py
```

A interface gráfica é aberta por padrão. Para usar o menu de terminal:

```bash
python main.py --terminal
```

No painel do gerente, a senha inicial é `111111`.
