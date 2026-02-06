# Clarice

A Lichess bot for practicing openings at configurable strength levels with interactive chat coaching.

Clarice plays opening moves from the [Lichess Masters database](https://lichess.org/api#tag/Opening-Explorer) — millions of real master games — then transitions to Stockfish at your chosen rating level. After each of your moves, she shows you what alternatives the masters played.

## Supported Openings

| Command | Opening | Bot Plays |
|---------|---------|-----------|
| `kid` | King's Indian Defense | White |
| `caro` | Caro-Kann Defense | White |
| `english` | English Opening | Black |

## Chat Commands

Type these in the game chat:

| Command | Effect |
|---------|--------|
| `kid`, `caro`, `english` | Select opening |
| `1000`, `1400`, `1800`, `2000`, `2200`, `2400`, `2600`, `2800` | Set strength |
| `hints on` / `hints off` | Toggle best move suggestions |
| `help` | List commands |

## How It Works

1. Challenge the bot on Lichess
2. Clarice greets you, tells you her color, and waits for you to pick an opening
3. Type an opening name in chat (e.g. `kid`)
4. She plays master-level opening theory from the Lichess Masters DB
5. Once out of book, she switches to Stockfish at your chosen rating
6. After each of your moves, she shows what masters played in that position

## Setup

### 1. Create a Lichess Bot Account

Create a **separate** Lichess account for the bot (the upgrade is irreversible).

Generate an API token at `lichess.org/account/oauth/token/create` with scopes:
- `bot:play`
- `challenge:read`
- `challenge:write`

Upgrade the account to BOT:

```
curl -X POST https://lichess.org/api/bot/account/upgrade -H "Authorization: Bearer YOUR_TOKEN"
```

### 2. Install

```
git clone https://github.com/H-Bombmxpwr/clarice.git
cd clarice
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
```

### 3. Configure

Copy `.env.example` to `.env` and fill in your token:

```
LICHESS_BOT_TOKEN=lip_your_token_here
STOCKFISH_PATH=stockfish/stockfish/stockfish-windows-x86-64-avx2.exe
```

Stockfish must be downloaded separately from [stockfishchess.org](https://stockfishchess.org/download/) and placed in the `stockfish/` directory.

### 4. Run

```
python run.py
```

Then challenge the bot from your main Lichess account.

## Strength Levels

| Rating | Stockfish UCI_Elo | Explorer Filter | Move Time |
|--------|-------------------|-----------------|-----------|
| 1000 | 1000 | 1000-1200 | 0.5-2s |
| 1400 | 1400 | 1200-1600 | 0.5-2s |
| 1800 | 1800 | 1600-2000 | 0.3-1.5s |
| 2000 | 2000 | 1800-2200 | 0.3-1.5s |
| 2200 | 2200 | 2000-2400 | 0.2-1s |
| 2400 | 2400 | 2200-2500 | 0.2-1s |
| 2600 | 2600 | 2400+ | 0.1-0.8s |
| 2800 | 2800 | 2500+ | 0.1-0.5s |

## Requirements

- Python 3.12+
- Stockfish
- Lichess BOT account with API token
