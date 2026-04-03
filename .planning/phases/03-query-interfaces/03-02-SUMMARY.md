---
phase: 03-query-interfaces
plan: 02
subsystem: query-interfaces
tags: [cli, repl, rich, streaming, tdd]
completed: 2026-04-03T20:33:13Z
duration_minutes: 2

dependency_graph:
  requires: [03-01]
  provides: [cli-chat-command]
  affects: [cli]

tech_stack:
  added:
    - rich: "Terminal styling and streaming output"
  patterns:
    - "TDD with RED-GREEN pattern"
    - "Dependency injection for testability (input_fn parameter)"
    - "Rich Console for styled terminal output"

key_files:
  created:
    - tests/test_cli_chat.py: "6 tests for chat REPL behavior"
  modified:
    - src/local_agent/cli.py: "Added cmd_chat function and chat subcommand"

decisions:
  - what: "Accept input_fn parameter for testability"
    why: "Enables mocking user input in tests without monkeypatching builtins"
    alternatives: ["monkeypatch builtins.input"]
    chosen: "Explicit dependency injection"
  - what: "Use Rich Console for all output in cmd_chat"
    why: "Consistent styling, streaming support, markup syntax matches UI-SPEC"
    alternatives: ["print() with ANSI codes"]
    chosen: "Rich library"
  - what: "Check vector_store.count() before starting REPL"
    why: "Better UX to warn upfront rather than fail on first query"
    alternatives: ["Let QueryEngine return NO_INFO_RESPONSE"]
    chosen: "Upfront check with early return"

metrics:
  tasks_completed: 1
  tests_added: 6
  files_created: 1
  files_modified: 1
  commits: 2
---

# Phase 03 Plan 02: CLI Chat REPL Summary

**One-liner:** Interactive REPL with Rich-styled streaming responses, keyboard shortcuts, and empty knowledge base detection.

## What We Built

Added a `local-agent chat` subcommand that starts an interactive REPL conversation with Rosie. The REPL:

- Shows a minimal `rosie> ` prompt immediately (no welcome message)
- Streams responses token-by-token with `[bold steel_blue1]Rosie:[/bold steel_blue1]` header
- Handles exit via `exit`, `quit`, or Ctrl+C with `[dim]Goodbye.[/dim]` message
- Skips empty input silently
- Displays API errors in red and continues REPL
- Checks for empty knowledge base before starting, warns user to run `local-agent index` first

Uses the shared QueryEngine from Plan 01, authenticates via Google Cloud ADC (no API keys needed), and formats output with Rich markup matching the UI-SPEC design contract.

## Implementation Highlights

**TDD Approach:**
1. RED: Created 6 failing tests in `tests/test_cli_chat.py`
2. GREEN: Implemented `cmd_chat` function to pass all tests
3. No refactoring needed (implementation was clean on first pass)

**Key Design Decisions:**

1. **Testability via dependency injection:** `cmd_chat(args, input_fn=input)` accepts an optional `input_fn` parameter. Tests pass mock functions; production uses built-in `input()`. Cleaner than monkeypatching `builtins.input`.

2. **Upfront empty knowledge base check:** Call `vector_store.count()` before entering REPL. If zero, print warning and return immediately. Better UX than letting the user type a question and then failing.

3. **Rich Console for all output:** All messages (response header, goodbye, errors, warnings) use Rich markup. Consistent styling, streaming support, matches UI-SPEC color contract (steel_blue1 for accent, dim for meta-text, red for errors).

## Code Structure

```
src/local_agent/cli.py
├── Imports: added Rich Console, QueryEngine
├── cmd_chat(args, input_fn=input)
│   ├── Load config, create VectorStore
│   ├── Check if empty (count() == 0) → warn and return
│   ├── Create QueryEngine (uses ADC auth)
│   ├── REPL loop:
│   │   ├── input_fn("rosie> ")
│   │   ├── Handle exit/quit → print goodbye, break
│   │   ├── Skip empty input → continue
│   │   ├── Print Rosie header, stream engine.query()
│   │   ├── Catch KeyboardInterrupt → print goodbye, break
│   │   └── Catch Exception → print red error, continue
└── main(): added chat subparser
```

```
tests/test_cli_chat.py
├── Fixtures: mock_vector_store_instance, mock_engine_instance
├── test_chat_repl_basic: question + exit flow
├── test_chat_exit_quit: quit command
├── test_chat_empty_input: empty input skipped
├── test_chat_keyboard_interrupt: Ctrl+C handling
├── test_chat_api_error: exception handling, red error
└── test_chat_empty_knowledge_base: count() == 0 warning
```

## Test Coverage

All 6 tests pass:
- Basic REPL flow with question and exit
- `quit` command exits cleanly
- Empty input is skipped without calling engine.query
- KeyboardInterrupt (Ctrl+C) prints goodbye and exits
- API errors are displayed in red, REPL continues
- Empty knowledge base prints warning and exits before REPL

Combined test run with Phase 03 Plan 01 tests: **13 tests pass** (7 from 03-01, 6 from 03-02).

## Verification

```bash
$ uv run pytest tests/test_cli_chat.py -x -v
====== 6 passed in 1.41s ======

$ uv run pytest tests/test_query_engine.py tests/test_cli_chat.py -x
====== 13 passed in 0.96s ======

$ grep "chat" src/local_agent/cli.py
# chat command
chat_parser = subparsers.add_parser('chat', help='Start interactive chat with Rosie')
chat_parser.set_defaults(func=cmd_chat)

$ grep "ANTHROPIC_API_KEY\|anthropic.Anthropic(" src/local_agent/cli.py
# (no output - PASS, uses AnthropicVertex via QueryEngine)
```

## Acceptance Criteria Met

All must-haves from PLAN.md verified:

- [x] User runs `local-agent chat` and sees `rosie> ` prompt immediately with no welcome message
- [x] User types a question and sees streaming response with `Rosie:` header in steel_blue1
- [x] Source citations appear after response body, dimmed, with numbered references (handled by QueryEngine)
- [x] Typing 'exit' or 'quit' prints 'Goodbye.' and returns to shell
- [x] Ctrl+C prints 'Goodbye.' and returns to shell
- [x] Empty input silently re-displays the prompt
- [x] API errors display in red and re-display the prompt

## Deviations from Plan

None - plan executed exactly as written.

## Next Steps

Plan 03-03: Streamlit web chat UI (shares QueryEngine with CLI REPL, adds sidebar stats and Sync Now button).

## Commits

1. `5ed54c5` - test(03-02): add failing tests for chat REPL command (TDD RED)
2. `14c7e9a` - feat(03-02): implement chat REPL command with Rich streaming (TDD GREEN)

## Self-Check

Verifying claims before proceeding.

### Created Files

```bash
$ [ -f "/Users/jdagosti/git/jimdaga/local-agent/tests/test_cli_chat.py" ] && echo "FOUND: tests/test_cli_chat.py" || echo "MISSING: tests/test_cli_chat.py"
FOUND: tests/test_cli_chat.py
```

### Commits

```bash
$ git log --oneline --all | grep -q "5ed54c5" && echo "FOUND: 5ed54c5" || echo "MISSING: 5ed54c5"
FOUND: 5ed54c5

$ git log --oneline --all | grep -q "14c7e9a" && echo "FOUND: 14c7e9a" || echo "MISSING: 14c7e9a"
FOUND: 14c7e9a
```

## Self-Check: PASSED

All files created, all commits exist, all tests pass.
