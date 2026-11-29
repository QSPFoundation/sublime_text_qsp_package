# QSP Syntax Highlighting Repair Plan

## 1. Goal and Scope

This plan addresses logical errors and missed cases found in the current QSP Sublime Text syntax after the shared-base refactor. It reconciles the open highlighting items in [`todo.md`](todo.md) with the actual implementation and defines the fixes, regression tests, and acceptance criteria.

This document is a plan only. No syntax, plugin, completion, or test implementation is changed by this audit.

### In scope

- [`QSP.sublime-package/qsp.sublime-syntax`](QSP.sublime-package/qsp.sublime-syntax)
- [`QSP.sublime-package/qsp.qloc.sublime-syntax`](QSP.sublime-package/qsp.qloc.sublime-syntax)
- [`QSP.sublime-package/qsp_base.sublime-syntax`](QSP.sublime-package/qsp_base.sublime-syntax)
- `QSP.sublime-package/syntax_test_*.qsps` and `syntax_test_*.qloc`
- `_disdocs/syntax_highlighting/`
- Scope consumers in `QSP.py` and `qSpy/vars_scanner.py`, only where a syntax change can break them
- Highlighting-related completions, command tips, snippets, folding preferences, and syntax documentation

### Out of scope

- Builder, workspace, and preprocessor algorithm changes. The converter header parser may change only where needed for S-10 symbol-region compatibility.
- A full QSP semantic analyzer or compiler inside Sublime Text
- Implementing every possible statement-arity rule without an agreed policy
- Committing changes; the user manages commits

## 2. Current Architecture and Invariants

| File | Role |
| --- | --- |
| `qsp_base.sublime-syntax` | Hidden shared syntax for location bodies: statements, expressions, comments, strings, blocks, headers, variables, and markers |
| `qsp.sublime-syntax` | `.qsps` file syntax: `QSP-Game` header, `# name` / `--` location boundaries, and inter-location text |
| `qsp.qloc.sublime-syntax` | `.qloc` syntax: one file is one location; boundary-like lines are cosmetic statements and do not open or close a block |

The following invariants must survive every repair:

1. `source.qsp` remains the qsps root scope; `source.qsp.qloc` remains a child so `source.qsp` selectors apply to both formats.
2. Real qsps location boundaries are recognized only at column 0. The real end marker is `--`, never a single `-`.
3. A qloc file is always location-body code. A line resembling a qsps boundary must not hide valid code such as `#result = ...` or `--2`.
4. Strings and comments shield their contents from structural header, bracket, and block rules.
5. Plain and braced body modes are distinct. Entering `(` or `[` inside `{ ... }` must not silently revert to plain-body semantics.
6. Generated `*_braced` contexts are never edited manually. The plain source contexts are changed, then `gen_braced.py --write` is run.
7. Existing `avs_*` marker scopes remain stable unless all consumers and tests are updated together.
8. Invalid diagnostics must not reject grammar-legal multiline expressions, unary operators, Unicode identifiers, or documented preprocessor indentation.
9. A qsps location name is non-empty; separator and trailing whitespace remain outside `entity.name.location.qsp meta.start_location.qsp`.

## 3. Validation Baseline

The repository gate was run before writing this plan:

```text
python -B _disdocs/syntax_highlighting/check_all.py
RESULT: PASS
```

Recorded baseline:

- All three syntax files load as YAML.
- No missing `include`/`push` references or undefined `{{variables}}`.
- Regex brace checks pass.
- Plain/braced pairing passes for 17 marked pairs.
- The generated region is current for 26 braced twins.
- Eleven syntax-test files pass assertion-geometry checks with zero problems.

The gate does **not** prove semantic tokenization. It does not run Sublime Text, evaluate Onigmo matches against real buffers, or verify that a scope assertion describes the intended grammar construct. It therefore complements, rather than replaces, the live Sublime Text runs recorded in the workstream statuses below.

As an additional grammar cross-check, the QSP code analyzer accepted the following forms without syntax errors: nested multiline parentheses, leading `or` inside multiline parentheses, a leading comma inside a multiline tuple, tab-based `_` continuation, `<<-1>>`, `<<(-1)>>`, bare newlines inside `<< ... >>`, `else ! comment:`, a body line beginning with `-2`, and the issue #4 single-line `if` example. This supports the grammar interpretation but does not replace Sublime scope tests.

## 4. TODO Reconciliation

Status meanings:

- **Confirmed open**: source or grammar evidence shows a real mismatch.
- **Partial**: the main feature exists, but documented exceptions remain.
- **Verify in ST**: implementation looks fixed or stale, but a live scope test is required before closing the TODO.
- **Separate feature**: not primarily a syntax-grammar fix.
- **Version policy**: valid QSP feature whose support depends on the package’s target QSP version.
- **No action**: placeholder or already-completed item.

| TODO item | Current evidence | Status | Disposition |
| --- | --- | --- | --- |
| Full syntax analysis/restructuring | Shared hidden base plus qsps/qloc front ends is implemented | Completed | Keep architecture; repair state handling rather than reintroduce duplication |
| Unclosed `(`, `[`, `{` highlighting | Depth-aware bracket stacks, boundary recovery, and braced-body-preserving bracket contexts are implemented | Completed | Preserve S-01/S-03/S-04 regressions |
| `}` after `end` must not become a comment | Braced body and `comment_after_end_in_brace` are covered by regression fixtures | Completed | Keep as regression coverage |
| `avs_*` marker unification | Marker scopes are present and consumed by plugin code | Completed | Preserve compatibility |
| `_` line continuation | Literal space + `_` + newline opens a short continuation frame and resumes the exact parent context | Completed | Committed as `673c656`; live ST passed |
| “Real” syntax autotest | Eleven qsps/qloc fixtures and a static gate exist; the S-14 live run is user-confirmed | Completed | Preserve the full inventory and both static/live gates |
| Inline bracket punctuation | S-11 is committed as `c09fa92`; its regressions are included in the user-confirmed S-14 live run | Completed | Preserve the `func(...)` and S-11 regressions |
| Inter-location text color/autocomplete | `meta.gametext.qsp`, comment coloring, and scope-based completion are implemented | Completed | Keep; test unnamed views |
| New-location completion in unnamed view | Scope-based completion and post-load syntax tuning are committed as `0821e87`; the user confirmed `newloc`, `#`, and `# ` | Completed | Preserve the isolated UI regression and nameless-view behavior |
| New-game snippet in unnamed view | The separate command/template path is committed as `0821e87`; the user confirmed `qspgame` and the new-game command | Completed | Preserve the isolated UI regression |
| Operators requiring an argument | S-12 is committed as `5164e58`; syntax covers grammar operands plus bare `goto`/`jump`, while the analyzer owns full builtin arity | Completed | Preserve the S-12 fixtures and syntax/analyzer boundary |
| Location folding | Implemented; indentation folding is enabled so other folds remain available; the stale comment is corrected in S-15 | Completed | Preserve both location and indentation folding |
| Issue #4: colon at end of a single-line comment | Structural header colons are parsed lexically and the exact issue fixture passes | Completed | Preserve S-02 regression coverage |
| Unmatched quotes in location names/closing tags | Syntax, converter, and preprocessor regressions pass; S-14 is committed as `0821e87` and user-confirmed | Completed | Preserve the corrected boundary fixture and exact caret spans |
| `_disdocs/todo_ex.md` bracket failures | Same-type nested brackets now use separate stack frames | Completed | Preserve S-01 regression coverage |
| `#result = -#result` | qloc cosmetic markers require separators, so typed variables remain code | Completed | Committed as `eb5af89`; preserve qloc assertions |
| `local a = ` | The declaration regex requires a non-whitespace value; malformed input falls back to `invalid.illegal.qsp`; S-14 is user-confirmed | Completed | Preserve the syntax and local-highlighting regressions |
| `alias` | Package targets QSP 5.9.6+; `ALIAS` is a declaration integrated across syntax, completions, tips, PEG reference, and tests; S-13 live verification passed | Completed | Preserve the declaration scope and cross-layer contract |
| Loop-local `i` shown as global | Declaration regions now stop at the separator's exclusive begin; the fixture treats quoted `$log` as a string and has no `end` after the single-line loop; scanner regressions pass | Live confirmed | Preserve the fixture and scanner regression |
| `insvar` without snippet/info | `INSVAR` is integrated across syntax, completions, and `QSP_CMD_TIPS`; project conventions do not require a separate snippet; S-13 live verification passed | Completed | Preserve completion, tip, and regression coverage |
| `or` and other word operators after a newline inside brackets | Multiline bracket continuation handles line-leading word operators | Completed | Preserve S-05 regression coverage |
| QSP-Docs universal prefix | Reference prefixes are optional in S-11; the regressions are included in the user-confirmed S-14 live run | Completed | Preserve numeric and range regressions |
| Comma in multiline brackets | End-of-line and line-leading commas are handled by continuation rules | Completed | Preserve S-05 regression coverage |
| Indented preprocessor commands | Manual explicitly allows indentation; S-09 uses horizontal indentation outside capture 1 | Completed | Static gate and live Sublime Text fixtures passed; preserve coverage |
| Location-header whitespace and exact name spans | S-10 is committed as `176a8c5`; no outstanding issue is reported | Completed | Preserve syntax, converter, and whitespace-fixture regressions |
| `???` | Placeholder | No action | None |

## 5. Repair Workstreams

### S-01 — Replace bracket lookaheads with real nesting state

**Priority:** P0
**Affected:** `brackets_multiline`, `multiline_round`, `multiline_square`, `brackets_inline`, `unbalanced_bracket_head`

**Problem**

The multiline opener decides whether a bracket is open by searching the rest of the line for any closing bracket. It does not count nesting and does not fully protect quoted text. For example:

```qsp
set $x = ((1) +
    2)
```

The inner `)` makes the outer `(` look closed on the first line. The same mechanism explains why nested `[2,5]` can hide an outer multiline `[` in `todo_ex.md`.

**Fix**

1. Stop inferring bracket lifetime from a whole-line lookahead.
2. Push a context for every `(` and `[`. A same-line closer pops it; a later-line closer keeps the context alive.
3. Keep nested same-type brackets as separate stack frames.
4. Recognize an unmatched `)` or `]` at the location-body top level as invalid.
5. Ensure strings, apostrophes, comments, and braced code are tokenized before bracket rules can inspect their contents.
6. Remove or replace `unbalanced_bracket_head`; header state must not depend on a non-nesting regex.

**Regression cases**

- `((1) +` followed by `2)`
- `[1, [2, 3],` followed by `4]`
- Parentheses and square brackets inside quoted strings
- Nested brackets inside comments
- Unmatched closing `)` and `]`
- Both qsps and qloc variants

**Acceptance**

Every opener has a matching stack frame; every closer pops exactly one frame; no later line loses multiline-expression protection because an inner bracket closed earlier on the same line.

### S-02 — Parse structural header colons lexically

**Priority:** P0
**Affected:** `if_strict_tail`, `act_strict_tail`, `elseif_strict_tail`, `elseif_permissive_tail`, `pend_block_strict`, `pend_block_soft`, `pend_inline`, `loop_strict_head`, pending header contexts, `multiline_actions_else`

**Problem**

Whole-line lookaheads search for a colon without knowing whether it belongs to a string, comment, or nested bracket. This causes at least three failures:

```qsp
if $args[1]='': $args[1]='[string]' else $args[1]=$args[1] & ! управление:
```

The comment colon can make a valid single-line `if` look like a multiline header. This is the exact issue #4 shape.

```qsp
if $s = "hello:
world": *pl "one-line form"
else
end
```

The colon inside the multiline string can open a false block.

```qsp
if (strpos($s, ':') =
    1): *pl "one-line form"
```

The colon inside `':'` can make `pending_inline_pop` fire before the real header colon.

The invalid `else <condition>:` arm also runs before the valid `else !comment:` arm, so a legal commented multiline `else` can be marked invalid.

**Fix**

1. Introduce explicit header-expression state for `if`, `act`, `loop`, and `elseif`.
2. In header state, consume strings and comments through their own contexts before testing punctuation.
3. Let nested bracket contexts suspend the header until they close.
4. Treat only a colon at the current lexical top level as structural.
5. Decide block versus single-line form from the text after that structural colon, not from the last colon found by a greedy/lazy line scan.
6. Move or constrain the invalid `else <condition>:` rule so a tail beginning with `!` is handled as a comment.
7. Preserve current meta scopes and `avs_*` markers for block openers.

**Regression cases**

- Exact issue #4 line
- Colon inside single- and double-quoted strings
- Colon inside a multiline string
- Colon inside nested brackets
- `if ...: ! comment:` and `if ... ! comment:` distinction
- `else ! комментарий:` followed by body and `end`
- `elseif` with multiline bracket and inline body
- `act` and `loop` variants of the same cases

**Acceptance**

A colon inside a string, comment, or nested bracket never changes block state. A real top-level colon deterministically selects single-line or multiline form.

### S-03 — Correct boundary guards and deep recovery

**Priority:** P0
**Affected:** `wrongclose`, `wrongclose_locend`, `elseif_else_final`, `final_guard`, `dead_code_comment`, block-body guards

**Problem**

- `wrongclose` treats any indented line beginning with a single `-` as a destructive boundary. A valid body such as `-2` is rejected and pops a block.
- `wrongclose_locend` allows indentation before `--`, although real qsps boundaries require column 0.
- `final_guard` and `dead_code_comment` inherit the same single-`-` exit condition.
- Guards pop only one stack level. After deeply nested unclosed constructs, a real location end can leave stale contexts on the stack.

**Fix**

1. Use `^--` at column 0 as the only destructive qsps location-boundary signal inside nested contexts.
2. Remove every single-`-` boundary heuristic.
3. Prefer zero-width unwind rules that pop nested contexts without consuming the `--` line, allowing the line to reach the location-root rule.
4. Mark the boundary invalid only at the designated recovery point, then return cleanly to `gametext`.
5. Keep indented `--` as ordinary code unless another grammar rule explicitly consumes it.
6. Add deep-nesting recovery tests instead of avoiding assertions after destructive cases.

**Regression cases**

- `act "x":` / `-2` / `end`
- `(1 +` / `    -2)`
- Indented `--2` inside an expression
- Real column-0 `--` inside one, two, and three nested unclosed containers
- Code after a recovered boundary begins in `meta.gametext.qsp`

**Acceptance**

Unary minus is never a location boundary. Indented `--` is never a real qsps boundary. A real boundary unwinds all stale container/header contexts and leaves the next line in the correct root state.

### S-04 — Preserve braced-body mode across multiline brackets

**Priority:** P0
**Affected:** `multiline_round`, `multiline_square`, `location_body`, `location_body_braced`, `gen_braced.py`

**Problem**

Both multiline bracket contexts include `location_body`. If the bracket was opened inside `{ ... }`, parsing silently switches back to plain-body semantics. Comments, `}` handling, and nested blocks can then be highlighted incorrectly.

**Fix**

1. Make multiline bracket contexts body-mode aware.
2. Add braced twins through the existing `# @braced: auto` mechanism.
3. Ensure bracket push sites select the correct twin from plain or braced body contexts.
4. Regenerate the guarded region; do not edit generated twins manually.
5. Extend the generator/checker if the new include pattern cannot be represented mechanically.

**Regression cases**

```qsp
dynamic {
    set $x = (
        1 +
        2
    )
    ! comment before closing brace
}
```

Repeat with `[ ... ]`, nested braces, and a bracket that opens and closes on one line.

**Acceptance**

Inside `{ ... }`, multiline brackets retain `meta.block.qsp` behavior, brace-aware comments, and braced block rules until the bracket closes.

### S-05 — Model multiline expression continuation and operands correctly

**Priority:** P0
**Affected:** `continuation_tail`, multiline bracket contexts, `operacion`, `operacion_subex`, `left_operand`, `right_operand`, `users_variables`

**Problem**

Continuation protection only recognizes an operator or comma at the end of the previous line. The grammar allows whitespace and newlines around operators inside multiline expressions, so legal forms such as the following can still be marked invalid:

```qsp
set $x = (
    $a
    or $b
)
```

```qsp
set $x = [1
    , 2]
```

Additional operand defects:

- `left_operand` omits `]`, so an operator after a tuple/index can be treated as missing a left operand.
- `\w` is ASCII-only in the relevant Onigmo behavior, while QSP identifiers use Unicode letters.
- The indentation continuation rule omits word operators such as `and`, `or`, `mod`, and `no`.
- There is no true “expecting operand / have operand” state, so heuristics multiply.

**Fix**

1. Introduce continuation rules for both end-of-line and start-of-line operators/commas inside bracket contexts.
2. Include word operators and unary `no` where grammatically valid.
3. Treat `&` as expression concatenation only in expression contexts; retain its statement-separator meaning elsewhere.
4. Add `]` to the closed-operand set.
5. Replace ASCII-only identifier fragments with the same Unicode classes used by `users_variables`.
6. Prefer explicit continuation state over increasingly broad negative lookaheads.
7. Keep diagnostics for genuinely missing operands, but do not reject a line merely because its operand is on the next line.

**Regression cases**

- `or`, `and`, `mod`, and `no` at the start of a continuation line
- Symbol operators at the start of a continuation line
- Leading comma inside `[ ... ]`
- `&` concatenation inside brackets and statement separation outside brackets
- Operator after `]`
- Cyrillic and other Unicode identifiers on both sides of operators
- Genuine `1 +` with no continuation context remains invalid

**Acceptance**

All grammar-legal multiline operator placements are valid; genuinely missing operands are still marked; Unicode identifiers behave like ASCII identifiers.

### S-06 — Align `<< ... >>` with multiline expression grammar

**Priority:** P0
**Affected:** `subex`, `operacion_subex`, `subexpression`

**Problem**

The PEG grammar defines:

```peg
stringSubexpression = "<<" mws multilineExpression mws ">>"
```

and allows newlines around the embedded expression. `subex` currently marks a bare newline invalid. It also lacks the unary-minus rule used by ordinary expressions, so `<<-1>>` and `<<(-1)>>` can be misdiagnosed.

**Fix**

1. Remove the blanket invalid-newline rule from `subex`.
2. Keep `>>` as the closing delimiter and ensure `>` operator rules cannot consume it.
3. Add unary-minus handling before binary missing-operand checks.
4. Apply the same Unicode operand and continuation fixes as S-05.
5. Preserve nested strings and code-block behavior allowed by the grammar.

**Regression cases**

- `msg "<<-1>>"`
- `msg "<<(-1)>>"`
- `msg "<<` / `-1` / `>>"`
- `msg "<<1 +` / `2>>"`
- Unicode operands and nested brackets
- A literal `>` inside the embedded expression that is not part of `>>`

**Acceptance**

The analyzer-valid embedded-expression forms receive no `invalid.illegal.qsp`; the closing `>>` remains correctly scoped.

### S-07 — Implement `_` as a cross-line continuation

**Priority:** P1
**Affected:** `separator_continuation`, statement/expression contexts, continuation tests

**Problem**

The grammar defines `lineContinuation = space "_" newline`, where `space` may be a space or tab, but real QSP players only recognize a literal ASCII space followed by `_`. The syntax already matches that literal form and merely assigns a scope. It does not carry parser state into the next line, so the next line can be treated as a new statement or a leading operator can be marked invalid.

**Fix**

1. Keep the literal space-plus-`_` form before a line ending; do not add tab continuation support, because real players do not accept it.
2. Add a continuation frame or equivalent state that survives the newline.
3. Resume the appropriate statement/expression context on the next line.
4. Do not treat the continuation marker inside strings or comments as code unless the grammar explicitly does so.
5. Preserve `avs_longstring` for consumers.

**Regression cases**

- Space continuation: `set $x = 1 + _` / `2`
- Negative control: tab plus `_` at end of line does not activate continuation
- Continuation before an operand, operator, and comma
- Continuation inside brackets and braced code
- Text after the completed continued statement returns to normal state

**Acceptance**

The next line is parsed as part of the same statement/expression; no false missing-left-operand diagnostic appears.

### S-08 — Stop qloc cosmetic boundaries from hiding valid code

**Priority:** P0
**Affected:** `qsp.qloc.sublime-syntax#main`, qloc syntax fixture

**Problem**

The qloc rule `^#\s?.+$` captures every column-0 line beginning with `#`. This includes valid system-variable code such as:

```qsp
#result = -#result
```

The `--` rule similarly captures `--2`, even though qloc has no real location block and the line may be a repeated unary-minus expression.

**Fix**

1. Restrict the cosmetic qloc start marker to a form that cannot be confused with a typed variable, for example `^#[ \t]+...`.
2. Restrict or remove the cosmetic qloc end marker so `--2` remains code. If retained for visual compatibility, require a delimiter after `--`.
3. Keep all other qloc lines in `location_body`.
4. Add qloc assertions for `#result`, `#args`, `$result`, `%result`, and `--2`.

**Acceptance**

Typed system variables and unary-minus expressions are highlighted by the shared body syntax, while deliberate marker-like comment lines still receive their cosmetic marker scopes.

### S-09 — Allow documented preprocessor indentation

**Priority:** P1
**Status:** Completed; static gate and live Sublime Text verification passed.
**Affected:** `preprocessor`, qsps/qloc syntax fixtures, `check_syntax_asserts.py`

**Problem**

The preprocessor manual explicitly allows leading indentation before `!@pp:`. The syntax rule was anchored directly to `!`, so indented directives were highlighted as ordinary comments or text even though the builder accepts them.

**Implementation**

1. The shared match is `^[ \t]*(\!@pp\:.*)$`; only spaces and tabs are accepted before the directive.
2. Capture 1 retains `meta.preprocessor.qsp diff.deleted.qsp avs_preprocessor`, so indentation is outside the preprocessor scope.
3. Existing inclusion points are unchanged: inter-location text, plain and braced location bodies, qloc, and multiline strings.
4. Ordinary comment contexts still shield directive-like text because they do not include `preprocessor`.
5. `check_syntax_asserts.py` now permits negative-only assertions on whitespace, allowing the indentation exclusion to be tested without weakening positive caret checks.

**Regression cases**

- Column-0, space-indented, and tab-indented directives between locations and in qsps/qloc bodies
- Directive inside `dynamic { ... }`
- Directive inside multiline single- and double-quoted strings
- Indentation explicitly excluded from `avs_preprocessor`
- Directive-like text inside an ordinary multiline comment remains `comment.qsp` without `avs_preprocessor`

**Acceptance**

Every builder-valid directive position receives the preprocessor scope; indentation and ordinary-comment contents do not. Static checks and the live Sublime Text scope run pass, so S-09 is closed.

### S-10 — Align location-start whitespace with grammar and converter

**Priority:** P1
**Status:** Completed; committed as `176a8c5`. No outstanding S-10 issue is currently reported.
**Affected:** `qsp.sublime-syntax#location_def`, `qsp.qloc.sublime-syntax#main`, `qSpy/converter/qsps_file.py`, syntax/converter regressions, `.gitattributes`

**Problem**

The grammar permits any number of spaces or tabs after a column-0 `#`. The old qsps rule allowed at most one whitespace character and included trailing whitespace in capture 2. The converter trimmed its returned name but retained trailing whitespace in the symbol region consumed by workspace indexing.

**Implementation**

1. The qsps header rule is `^(#)[ \t]*(\S(?:[^\r\n]*?\S)?)[^\S\r\n]*\r?$`. Capture 1 is `#`; capture 2 is the complete non-empty name.
2. `[ \t]*` accepts horizontal separators only. `[^\S\r\n]*` keeps form-feed and vertical-tab trailing-trim behavior from B2 without consuming CR/LF.
3. The converter uses the same name span with one capture and derives `region` from `match.start(1)`/`match.end(1)`. The separate `rstrip()` is no longer needed.
4. qloc retains the S-08 mandatory `[ \t]+` separator, rejects empty/whitespace-only markers, and does not gain qsps block semantics.
5. `.gitattributes` disables only `blank-at-eol` for the two fixtures that intentionally contain trailing spaces/tabs; `blank-at-eof` and `space-before-tab` checks remain enabled.

**Regression cases**

- `#name`, `# name`, `#   name`, and a tab after `#`.
- Leading separators and trailing spaces/tabs excluded from the qsps name/meta scope.
- Internal double spaces retained in a multi-word name.
- Bare `#`, whitespace-only names, and indented headers rejected.
- qloc cosmetic markers keep their mandatory separator; `#result` and `#args` remain code.
- Exact converter regions for LF/CRLF, non-zero offsets, internal spaces, form-feed/vertical-tab trimming, and empty names.

**Validation**

- `check_all.py`: `RESULT: PASS`; S-10 semantic contracts pass; generated braced region is current.
- Python compilation and `git diff --check`: pass.
- Converter golden snapshots: unchanged; S-10/B2 relevant pin failures: 0.
- The full converter script still fails only because the pre-existing B12 reference corpus is absent.

**Acceptance**

Syntax and converter agree on the location-name span for all accepted whitespace forms. S-10 is closed; preserve the syntax, converter, and intentional-whitespace fixture regressions.

### S-11 — Close small tokenization and documentation gaps

**Priority:** P1
**Status:** Implemented and committed as `c09fa92`. Static checks pass, and the S-11 regressions are included in the user-confirmed S-14 live run.
**Affected:** `func_call`, `location_call`, `kw_calls`, `qspdocs`, operator variables

**Fixes**

1. In `func('location', ...)`, preserve `callable_locs.qsp`, scope the consumed opening parenthesis as `punctuation.section.parens.begin.qsp avs_paren_begin`, and push `multiline_round`. The generated braced twin pushes `multiline_round_braced`, so the closing `)` is valid and returns to the correct body mode.
2. Add word boundaries to `kw_calls` so substrings such as `mygoto` are not treated as call statements.
3. Location-call, jump-label, and `func(...)` first-argument matching now consume doubled-quote escapes before the closing quote while preserving their existing completion scopes.
4. QSP-Docs accepts optional `#`, `$`, and `%` prefixes, including plain numeric references such as `!@ 12 - description` and ranges such as `!@ 1 ... 3 - description`.
5. `=<` and `=>` are implemented as single two-sign operators, matching the checked grammar and QSP 5.7.0 behavior.
6. Qspdocs remains limited to qsps inter-location text. In qloc, documentation-shaped `!@` lines remain special comments; this policy is now covered by assertions.

**Regression cases**

- `func('location')`: opening and closing parentheses are punctuation, the string keeps `callable_locs.qsp`, and the closer is not `invalid.illegal.qsp`
- The same contract in braced qsps and qloc bodies, including return to the closing `}`
- `mygoto 'location'` is not a location call
- `goto 'it''s'`, `jump 'it''s'`, and `func('it''s')`
- QSP-Docs with `#`, `$`, `%`, and no prefix
- `=<` and `=>` are each scoped as one two-sign operator

**Acceptance**

No consumed punctuation loses its scope; keyword boundaries are correct; documentation references cover the agreed prefix set.

### S-12 — Define the missing-argument diagnostic policy

**Priority:** P1
**Affected:** `location_call`, `jump_to_label`, `operacion`, expression bracket contexts, `base_structure.md` policy tables

**Problem**

The syntax has special cases for several calls and heuristic operator checks, but no authoritative per-command arity model. The PEG deliberately does not encode argument counts. Broadly marking every operator or statement without an argument would create false positives for legal empty-argument and no-argument forms.

**Fix**

1. Inventory statements/functions with required, optional, and variadic arguments.
2. Store the policy in one reviewable table or explicit rule group.
3. Apply diagnostics only where the grammar and builtin documentation agree.
4. Keep semantic arity beyond syntax recognition in the analyzer/plugin when practical.
5. Document unsupported diagnostics instead of implying complete validation.

**Acceptance**

Every diagnostic has a documented reason and a positive/negative test. Legal no-argument forms are not marked invalid.

**Status**

Committed as `5164e58`. The reviewable policy and arity inventory are in [`_disdocs/syntax_highlighting/base_structure.md`](./_disdocs/syntax_highlighting/base_structure.md). Static syntax, generated-braced, assertion-geometry, and diff checks pass. The first live Sublime Text run found five fixture caret-position errors, now corrected; the corrected regressions are included in the user-confirmed S-14 completion.

**Policy result**

- Bare required location calls (`GOTO`/`GT`/`XGOTO`/`XGT`/`GOSUB`/`GS`) and `JUMP` remain syntax-invalid at statement boundaries, now case-insensitively and through comment/closing-brace boundaries.
- Empty parentheses, optional arguments, variadic ranges, and all other builtin arity remain analyzer-owned through `invalidBuiltinArgCount`.
- Body-level `&` is a statement separator; expression-level `&` inside brackets and `<< ... >>` requires both operands.
- Pushed expression contexts share lookbehind-based comma and ampersand diagnostics, including generated braced bodies.

### S-13 — Complete versioned builtin and plugin integration

**Priority:** P1
**Affected:** `kw_declarations`, `kw_statements`, completions, `QSP_CMD_TIPS`, snippets, target-version documentation

**Status**

Committed as `8ba326f`. The first live Sublime Text run found four `ARRKEY` caret-position errors across qsps/qloc; the fixtures were corrected, and the user confirmed the live rerun passes. S-14 was subsequently completed and committed as `0821e87`; S-15 is next.

**Target version**

The package explicitly targets **QSP 5.9.6+**. The qsps, qloc, shared base, PEG reference, README, and package inventory now state that target consistently.

**Integration result**

- `ALIAS` is a declaration, highlighted as `keyword.declaration.variables.qsp` alongside `local`/`set`/`let`, and is integrated across completions, `QSP_CMD_TIPS`, the PEG reference, examples, and qsps/qloc regressions.
- `ARRKEY` remains a function; completion, `$ARRKEY` tip, and qsps/qloc regressions were added. Its `1..2` arity stays analyzer-owned.
- `INSVAR` now has statement completion and `QSP_CMD_TIPS` coverage, plus qsps/qloc regressions. No snippet was added because existing snippets cover structural constructs, not ordinary statements.
- `CMDCLR` gained the missing statement completion found by the integration audit.
- `EXEC` has two distinct supported roles: `EXEC([строка])` is a player operator included in `kw_statements`, statement completions, and PEG `statementName`; `EXEC:` is the separate hyperlink-action prefix. The tip and regressions cover both.
- The static integration contract checks syntax, completions, tips, target version, and the external PEG reference when present.

**Acceptance**

The supported-version statement is explicit; every S-13 builtin has consistent syntax, completion, tip, reference, and test coverage. Full builtin arity remains analyzer-owned.

### S-14 — Verify plugin and UI scope consumers in live Sublime Text

**Priority:** P1
**Affected:** `QSP.py`, `qSpy/vars_scanner.py`, qsps/qloc/recovery fixtures, assertion geometry checker, manual test checklist

**Status**

Completed and committed as `0821e87`. The user confirmed the final live Syntax Test run and the manual UI checklist. Earlier live failures exposed the invalid single-line-loop fixture, the quoted `$log` expectation, nameless-view autocomplete failures, an accidental location-opening fixture heading, and two short location-name caret spans. All were corrected; the assertion checker now rejects partial line overruns.

**Required checks**

1. `loop local i=0 while i<arrsize('$log') step i+=1: *pl $log[i]` marks all four `i` occurrences local; quoted `$log` is a string, and only the unquoted body `$log` is global. The single-line loop has no `end`.
2. `local a = ` is invalid and does not create a bogus local region.
3. `#result = -#result` is valid in qloc and qsps location bodies.
4. New-location completion (`newloc`, `#`, `# `) and the `qspgame` snippet work in a nameless view with QSP syntax manually assigned.
5. New-game snippet behavior is tested separately in the same nameless-view setup.
6. Unmatched quotes in location names and closing tags are exercised through syntax, converter, and preprocessor paths.
7. All existing `avs_*` consumers still see their expected markers after S-01 through S-11.

**Acceptance**

A live Sublime Text run passes the syntax fixtures and the manual UI checklist. Static tests alone do not close these items.

**Implementation result**

- `vars_scanner.py` now ends local declaration regions at `separator.begin()`; the previous `begin() - 1` excluded the variable character adjacent to `=`, `while`, or `}` because Sublime regions already have exclusive ends.
- The `local` declaration regex requires a non-whitespace first assignment character, so `local a = ` no longer receives a declaration scope and reaches the invalid fallback.
- qsps/qloc fixtures cover loop-local variables, malformed `local`, and `#result = -#result`; qsps also covers unmatched quotes in location boundaries.
- Converter and preprocessor regressions preserve unmatched boundary quotes without errors.
- Isolated UI tests prove nameless-view new-location completion and the separate new-game command/template path without importing Sublime Text.
- Autocomplete tuning now also runs after modification, syntax-selection window/text commands, and completion queries, covering manual syntax assignment after `on_load`.
- The unmatched-quote qsps section heading now uses `!`; a column-0 `#` would open a real location and invalidate the boundary fixture's starting context.
- The two location-name assertions now use `//^^^^^^^^` to cover columns 3–10 exactly. `check_syntax_asserts.py` detects complete and partial caret overruns; one existing recovery assertion was shortened from four carets to the three characters of `--2`.

### S-15 — Refresh syntax documentation and stale comments

**Priority:** P2
**Affected:** `_disdocs/syntax_highlighting/*`, `Fold.tmPreferences`, `qsp.qloc.sublime-syntax` comments, syntax-fixture comments, `todo.md`, `package-content.md`, `plan_syntax.md`, `handoff.md`

**Fixes**

1. Update `base_structure.md` to the actual `source.qsp.qloc` scope and qspdocs inclusion policy.
2. Update or archive `qoder_st_syntax.md`, which still describes the removed duplicated syntax design.
3. Refresh `arch_scope_assertions.md` after adding semantic regressions.
4. Correct the `Fold.tmPreferences` comment: indentation folding is enabled.
5. Update TODO statuses only after the corresponding implementation and tests pass.
6. Keep generated-region instructions and validation commands accurate.

**Acceptance**

No current architecture document contradicts the three-file implementation or the new test inventory.

**Status**

Completed and committed as `698efbd`. The user confirmed all checks passed and folding behavior is unchanged. The architecture documents, archive notice, assertion guide, TODO/plan statuses, package inventory, folding comment, and stale fixture/comment references are synchronized. `check_all.py` reports `RESULT: PASS`, all 11 fixtures pass static geometry checks, core/UI/nesting regressions pass, and `git diff --check` is clean. No syntax semantics or generated braced contexts changed.

## 6. Test Strategy

### Current syntax fixtures

The implemented inventory contains 11 files:

- `syntax_test_qsp.qsps` and `syntax_test_qsp.qloc` — primary qsps/qloc regressions, including S-08–S-14.
- `syntax_test_qsp_nested_brackets.qsps` and `syntax_test_qsp_nested_brackets.qloc` — S-01/S-04/S-05 bracket stacks in both formats.
- `syntax_test_qsp_header_colons.qsps` — S-02 and the exact issue #4 fixture.
- `syntax_test_qsp_loc_end_guard.qsps`, `syntax_test_qsp_recovery.qsps`, and `syntax_test_qsp_recovery.qloc` — S-03 boundary guards and deep recovery.
- `syntax_test_qsp_subexpressions.qsps` — S-06, unary minus, bare newlines, and Unicode operands.
- `syntax_test_qsp_continuation.qsps` — S-07 literal-space `_` continuation.
- `syntax_test_qsp_multiline_headers.qsps` — multiline headers, excess `else`/`end`, and inline bracket punctuation.

Every fixture includes positive and negative assertions. In particular, a fix must not merely remove `invalid.illegal.qsp`; it must also prove that genuinely invalid input remains invalid.

### Static gate

After each syntax edit:

```powershell
python -B _disdocs/syntax_highlighting/gen_braced.py --write
python -B _disdocs/syntax_highlighting/check_all.py
```

Expected result: `RESULT: PASS`.

### Live Sublime Text matrix

Run `Tools → Build With… → Syntax Test` for every fixture, then manually verify:

- qsps and qloc syntax selection
- location folding and ordinary code folding together
- local/global variable highlighting
- unnamed-view completion and new-game snippet behavior
- scope markers used by `QSP.py` and `vars_scanner.py`
- no syntax compilation errors in the console

### Cross-layer checks

Use the QSP analyzer or existing converter/preprocessor tests to confirm that syntax fixtures remain valid QSP where intended. Analyzer acceptance is supporting evidence, not a substitute for scope assertions.

## 7. Implementation Order

1. Add failing regression fixtures for S-01, S-02, S-03, S-04, S-06, and S-08.
2. Repair bracket/header/boundary state and qloc marker conflicts.
3. Regenerate braced twins and run the static gate.
4. Repair expression continuation, Unicode operands, and `<< ... >>`.
5. Implement `_` continuation, preprocessor indentation, location whitespace, and small token gaps.
6. Define and implement the arity/version policies for S-12 and S-13.
7. Run plugin/UI verification for S-14.
8. Refresh documentation and TODO statuses in S-15.

## 8. Risks and Constraints

- **Regex complexity:** replacing a small lookahead with a large one can create catastrophic backtracking. Prefer stack contexts and local rules.
- **Scope compatibility:** themes and plugin code depend on existing scope names and `avs_*` markers.
- **Generated drift:** never patch the guarded braced region directly.
- **False-negative diagnostics:** removing an invalid rule without adding a negative test can make the syntax quieter but less correct.
- **Version drift:** `alias` must not be presented as supported without an explicit QSP-version decision.
- **Working-tree preservation:** `todo.md` and `_examples/examples_splitter/split_qsp_qsps.md` already contain unrelated user changes. Do not revert or overwrite them as part of this work.

## 9. Completion Criteria

The syntax repair phase is complete when:

- All P0 workstreams are implemented.
- All new fixtures pass in live Sublime Text.
- `check_all.py` reports `RESULT: PASS`.
- Generated braced contexts are current.
- Plugin scope consumers pass the manual matrix.
- The TODO matrix has been updated from evidence, not assumption.
- Syntax documentation matches the actual three-file architecture.
- No unrelated user working-tree changes are discarded.

**Current status:** S-01 through S-15 are complete. All acceptance criteria above are satisfied, and no open workstream remains in this plan.
