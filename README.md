# 🎯 Metas Tracker

Um rastreador de metas pessoais feito pra quem já se cansou de baixar aplicativo bonito, usar por três dias e depois esquecer que existe. Aqui a proposta é outra: abrir o terminal, marcar um "✓" no dia, e seguir a vida.

## Por que esse projeto existe?

Todo mundo já passou por isso: a gente promete que vai estudar inglês todo dia, ler 30 minutos antes de dormir, treinar três vezes por semana... e quando vê, já passaram duas semanas sem cumprir nada. O problema quase nunca é falta de vontade — é falta de **visibilidade**. A gente não enxerga o progresso, então não sente que está indo pra algum lugar.

Esse projeto nasceu da vontade de resolver isso de um jeito simples, sem frescura e sem depender de nuvem, assinatura ou notificação chata no celular. A ideia é ter um lugar onde:

- Você registra o que quer fazer **todo dia** (ou quase todo).
- Marca um check-in rápido quando cumpre.
- Vê, no fim do mês, **quantos dias você realmente apareceu pra si mesmo**.

É tipo aquele calendário de parede onde você colocava um adesivo pra cada dia que estudou pra prova — só que no terminal, bonito, rápido, e guardando seu histórico pra sempre.

## Como ele funciona?

Por baixo do capô, o projeto é bem direto:

- As metas e os check-ins ficam guardados num **banco SQLite local** (o arquivo `data/metas.db`). Nada sai do seu computador.
- Você interage de duas formas, do jeito que preferir:
  - **Pelo terminal**, com comandos simples tipo `python -m metas check 1`.
  - **Pelo navegador**, numa interface web leve feita com Flask — pra quem gosta de clicar no calendário em vez de digitar.
- Cada meta tem um objetivo diário (pode ser em horas, minutos ou "vezes") e vive dentro de um mês específico. Isso é proposital: metas grandes demais desanimam; metas mensais cabem na cabeça.
- Todo dia que você faz check-in vira um "✓" verde no calendário. Todo dia que passou sem check-in vira um "✗". Dias futuros ficam neutros, esperando você aparecer.

E tem o **streak** (sequência), que é meio viciante: quando você vê que está há 7 dias seguidos sem falhar, você pensa duas vezes antes de quebrar a corrente.

## O que dá pra fazer

- **Criar metas** pro mês atual (ou qualquer mês que você quiser planejar).
- **Fazer check-in** diário — se clicar/rodar duas vezes no mesmo dia, desfaz (é um toggle).
- **Ver um dashboard** com calendário mensal, barra de progresso, taxa de conclusão e sequência atual.
- **Consultar meses anteriores** pra ver como você se saiu.
- **Arquivar** metas que não fazem mais sentido, sem perder o histórico.
- **Adicionar anotações** no check-in (ex: "terminei o módulo 3", "correu 5km").

## Instalação

Você vai precisar de **Python 3.10 ou mais novo**.

```bash
# Clona o repositório
git clone https://github.com/seu-usuario/metas-tracker.git
cd metas-tracker

# Instala as dependências
pip install typer rich flask

# (Opcional) Instala como comando global, pra poder digitar só "metas"
pip install -e .
```

## Uso rápido

### Ver o dashboard do mês

```bash
python -m metas
```

### Adicionar uma meta

```bash
# Modo interativo (ele te pergunta tudo)
python -m metas add

# Ou já passando o nome direto
python -m metas add "Estudar inglês"
```

### Fazer check-in

```bash
# Escolhe a meta interativamente
python -m metas check

# Direto pelo ID
python -m metas check 1

# Em outro dia do mês (ex: esqueci de marcar ontem)
python -m metas check 1 --day 15

# Com uma anotação pra lembrar depois
python -m metas check 1 --notes "Completei o módulo 3"
```

> Rodou `check` duas vezes no mesmo dia? Ele **desfaz** o check-in. É de propósito — errar é humano.

### Outros comandos úteis

```bash
# Ver como foi outro mês
python -m metas status --month 3 --year 2026

# Listar todas as metas
python -m metas goals

# Incluindo as arquivadas
python -m metas goals --all

# Arquivar uma meta (sem apagar o histórico)
python -m metas archive 1

# Apagar de vez
python -m metas delete 1
```

### Modo web (pra quem prefere clicar)

```bash
flask --app metas.app:flask_app run
```

Depois é só abrir `http://localhost:5000` no navegador.

## Exemplo do dashboard

```
╔═════════════════════════════════════════════╗
║ 🎯 Metas Tracker                            ║
║ Rastreamento de metas pessoais com check-in ║
╚═════════════════════════════════════════════╝

📅 Abril 2026  Hoje: 23/04/2026

┌─ Estudar inglês  (1h diário)  12/23 dias  52%  🔥 4 dias seguidos ─┐
│  Seg  Ter  Qua  Qui  Sex  Sáb  Dom                                  │
│            ✓ 1  ✓ 2  ✓ 3  ✗ 4  ✓ 5                                  │
│  ...                                                                │
└──────────────────────────────────────────────────────────────────── ┘
```

## Tecnologias usadas

| Biblioteca | Pra quê serve |
|---|---|
| [Typer](https://typer.tiangolo.com/) | Monta a interface de linha de comando de um jeito limpo |
| [Rich](https://rich.readthedocs.io/) | Deixa o terminal colorido e com caixinhas bonitas |
| [Flask](https://flask.palletsprojects.com/) | Serve a interface web |
| SQLite (nativo do Python) | Guarda as metas e os check-ins localmente |

## Estrutura do projeto

```
metas-tracker/
├── metas/
│   ├── __init__.py       # Versão do pacote
│   ├── __main__.py       # Entry point (python -m metas)
│   ├── cli.py            # Comandos da CLI (Typer)
│   ├── app.py            # Servidor web (Flask)
│   ├── database.py       # Conversa com o SQLite
│   ├── display.py        # Componentes visuais (Rich)
│   ├── models.py         # Modelos de dados (dataclasses)
│   ├── templates/        # HTML da interface web
│   └── static/           # CSS e JS da interface web
├── data/
│   └── metas.db          # Seu banco de dados (criado automaticamente)
├── pyproject.toml
└── README.md
```

## Uma última coisa

Esse projeto não tenta te transformar numa pessoa perfeita, super produtiva, que acorda às 5h e corre 10km antes do café. Ele só serve pra você ver, **no fim do mês**, se aquilo que você disse que ia fazer... aconteceu. Se aconteceu, ótimo — aproveita o streak. Se não aconteceu, também tá tudo bem: abre de novo mês que vem e tenta de novo. O objetivo não é a perfeição, é a constância.

## Licença

MIT — use, modifique, compartilhe à vontade.
