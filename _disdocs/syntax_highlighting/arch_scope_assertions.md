# Scope-ассерты Sublime Text

## Как устроены утверждения

В Sublime Text штатный `Syntax Test` читает утверждения из строк с фиксированным
префиксом `//`. Блок подряд идущих ассертов относится к последней не-ассерт-строке.

- `// <- scope` — первая непустая позиция строки выше; используется в том числе для колонки 0.
- `// ^^^ scope` — символы строго над каретками. Колонки абсолютные: `//` занимает колонки 0–1, поэтому для колонки N после `//` нужно N−2 пробелов.
- `// ^^ scope -invalid.illegal.qsp` — положительное ожидание и запрещённый scope.
- Порядок scope значим: движок проверяет ожидаемую последовательность как упорядоченную подпоследовательность стека. Лишние внешние scope вроде `source.qsp` и `avs_*` не мешают.

Старые формы `! ^^^` и «голые» `^^^` движок не видит: такой файл может завершиться
с `Success: 0 assertions`. Все текущие фикстуры используют `//`.

## Текущий инвентарь

В пакете 11 фикстур:

| Файл | Синтаксис | Основное покрытие |
| --- | --- | --- |
| `syntax_test_qsp.qsps` | `qsp.sublime-syntax` | Основные qsps-регрессии, включая S-02–S-14 |
| `syntax_test_qsp.qloc` | `qsp.qloc.sublime-syntax` | Тело qloc, косметические маркеры, S-08–S-14 |
| `syntax_test_qsp_continuation.qsps` | `qsp.sublime-syntax` | S-07: литеральный пробел + `_`, цепочки продолжений и возврат в родительский контекст |
| `syntax_test_qsp_header_colons.qsps` | `qsp.sublime-syntax` | S-02: структурные двоеточия, issue #4, строки и комментарии |
| `syntax_test_qsp_loc_end_guard.qsps` | `qsp.sublime-syntax` | S-03: базовые guards границы `--` и восстановление после незакрытых кадров |
| `syntax_test_qsp_multiline_headers.qsps` | `qsp.sublime-syntax` | Многострочные заголовки `act`/`if`/`loop`/`elseif`, excess `else`/`end`, пунктуация однострочных скобок |
| `syntax_test_qsp_nested_brackets.qsps` | `qsp.sublime-syntax` | S-01/S-04/S-05: глубинные стеки круглых, квадратных и фигурных скобок |
| `syntax_test_qsp_nested_brackets.qloc` | `qsp.qloc.sublime-syntax` | Те же стековые инварианты в qloc |
| `syntax_test_qsp_recovery.qsps` | `qsp.sublime-syntax` | S-03: глубокий unwind, унарный минус, indented `--`, возврат в `gametext` |
| `syntax_test_qsp_recovery.qloc` | `qsp.qloc.sublime-syntax` | S-03: qloc-границы не разрушают тело и остаются косметическими statements |
| `syntax_test_qsp_subexpressions.qsps` | `qsp.sublime-syntax` | S-06: `<< ... >>`, унарный минус, переносы и Unicode-операнды |

Фикстуры правятся руками. Их колонки и ожидаемые scope проверяются отдельно от
движка Sublime, поэтому зелёный статический отчёт не доказывает семантику токенизации.

## Статическая проверка

```powershell
python -B _disdocs/syntax_highlighting/check_syntax_asserts.py
python -B _disdocs/syntax_highlighting/check_all.py
```

`check_syntax_asserts.py` проверяет 11 файлов и сообщает `проблем: 0`. Он ловит:

- инертные ассерты без `//`;
- каретки за концом строки, включая частичный перелёт;
- каретки на пробеле и неверную геометрию `<-`;
- слишком широкие спаны `punctuation.*`/`meta.*`;
- цели вне ожидаемой области.

Информационные предупреждения для намеренных целей в `meta.gametext.qsp` допустимы.
`--write` выполняет только механическую починку спанов `punctuation.*`/`meta.*`;
ожидаемые scope и смысл случаев всё равно требуют ручной проверки.

## Живая проверка

Финальный судья семантики — Sublime Text:

1. Синхронизировать `QSP.sublime-package` с `%APPDATA%\Sublime Text\Packages\QSP\`.
2. Перезапустить Sublime Text.
3. Открыть установленную фикстуру и выбрать `Tools → Build With… → Syntax Test`.
4. Повторить для каждой фикстуры инвентаря; включить `Package Development` в Settings.

S-13 подтверждён живым прогоном и закоммичен как `8ba326f`. S-14 подтверждён
пользователем и закоммичен как `0821e87`; его исправления включают геометрию
location-name carets и обнаружение частичных перелётов кареток. S-15 меняет только
документацию и комментарии, но фикстуры всё равно следует прогнать после синхронизации
пакета.
