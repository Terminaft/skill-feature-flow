# feature-flow

Скилл для Codex и Claude Code: каждая фича делается в отдельном worktree Orca и после реализации сама вливается в `main`.

## Как работает

1. `start <name>: <задача>` создаёт в Orca дочерний worktree на ветке `feature/<name>` и реализует задачу.
2. После проверок фича вливается в локальный `main` (`merge --no-ff`), worktree и ветка удаляются.
3. Затем скилл предлагает публикацию на выбор: push и деплой, только push (если push сам не деплоит) или оставить локально.

Скилл срабатывает и без явного вызова. Сначала он определяет тип запроса: новая фича (новая функциональность, несколько модулей, контракты, зависимости, рефакторинг) идёт через `feature/<name>`, точечная правка (баг, текст, небольшая доработка в одном модуле) — сразу в `main` коммитом `fix:`, без ветки и worktree. После правки push тоже предлагается на выбор.

Режимы:

| Команда | Что делает |
| --- | --- |
| `start <name>: <задача>` | Реализация, локальный мерж, очистка, предложение публикации |
| `start <name>` | Только создаёт worktree; после реализации закрывается так же |
| `finish [name]` | Локальный мерж, если ещё не сделан, затем push, деплой и удаление удалённой ветки |
| `run <name>: <задача>` | Всё сразу, включая push и деплой |

«Оставь на ревью» сохраняет worktree без мержа, «без пуша» отменяет публикацию в любом режиме. Подробности — в [SKILL.md](skills/feature-flow/SKILL.md).

## Требования

- Orca: скилл создаёт и удаляет worktree через её CLI.
- Скилл `orca-cli` (Orca ставит его в `~/.agents/skills`, Codex его видит). Если его нет, например в Claude Code, скилл читает `orca --help` сам.
- Основная папка репозитория на ветке `main`.

## Установка

### Codex

```sh
git clone https://github.com/Terminaft/skill-feature-flow.git ~/Projects/Skills/feature-flow
ln -s ~/Projects/Skills/feature-flow/skills/feature-flow ~/.codex/skills/feature-flow
```

Вызов: `$feature-flow start <name>: <задача>`.

### Claude Code

```text
/plugin marketplace add Terminaft/skill-feature-flow
/plugin install feature-flow@feature-flow
```

Скилл подхватывается по описанию задачи или вызывается как `/feature-flow:feature-flow`.

## Обновление

- Codex: `git -C ~/Projects/Skills/feature-flow pull`. Симлинк сразу указывает на новую версию.
- Claude Code: `/plugin marketplace update feature-flow`, затем `/plugin update feature-flow@feature-flow`. Claude Code кеширует плагин по версии, поэтому при каждом изменении скилла повышайте `version` в `.claude-plugin/plugin.json`.
- Уже запущенные сессии Codex и Claude Code новую версию не видят: нужна новая сессия.

## Структура

```text
skills/feature-flow/
  SKILL.md              режимы, правила веток и коммитов, куда идут исправления
  references/start.md   создание worktree
  references/finish.md  локальное закрытие и публикация
  agents/openai.yaml    карточка скилла для Codex
.claude-plugin/         манифесты плагина и маркетплейса для Claude Code
```

## Лицензия

[MIT](LICENSE)
