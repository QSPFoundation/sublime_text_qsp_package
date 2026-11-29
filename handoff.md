# Handoff: S-15 Syntax Documentation and Stale Comments

## Start Here

- Workspace: `d:/my/projects/github/JAD`
- Branch: `HungerG`
- S-13 implementation commit: `8ba326f` (`hg feat(syntax): new keywords`)
- S-14 implementation commit: `0821e87` (`hg fix(syntax, plugin): newloc, gameqsp tab-triggers in untitled view`)
- S-15 documentation commit: `698efbd` (`hg ref(docs): actualise`)
- The user selected **QSP 5.9.6+** as the package target.
- The user confirmed that S-14 is complete. The previous handoff still described its final live rerun as pending because that text was committed before the confirmation.
- S-15 is complete and committed as `698efbd`. The user confirmed all checks passed and folding behavior is unchanged.

## Communication and Workflow

- Communicate with the user in Russian.
- Keep this major change isolated; do not commit, push, discard, or revert unrelated user changes.
- Explain previous behavior, new behavior, validation, and exact manual verification steps.
- Never edit generated `*_braced` contexts manually. Change the plain source context and run `gen_braced.py --write` when required.

## S-15 Scope

1. Align `base_structure.md` with the three-file architecture, actual root scopes, `gametext`, and the qsps-only `qspdocs` inclusion policy.
2. Archive `qoder_st_syntax.md`, which still describes the removed duplicated two-file design.
3. Refresh `arch_scope_assertions.md` for all 11 current fixtures and the expanded static geometry checks.
4. Correct the `Fold.tmPreferences` comment: indentation folding is enabled.
5. Reconcile `todo.md` and `plan_syntax.md` statuses with committed and user-confirmed evidence.
6. Bring `package-content.md` up to date with the full syntax-test inventory.
7. Remove stale fixture/comment references to the old `diff` context and deleted `HANDOFF` sections.

## S-15 Result

- `base_structure.md` now documents `source.qsp`, `source.qsp.qloc`, `gametext`, and the qsps-only `qspdocs` inclusion policy.
- `qoder_st_syntax.md` is explicitly archived as a pre-refactor two-file design.
- `arch_scope_assertions.md` lists all 11 fixtures and current static/live validation rules.
- `Fold.tmPreferences` now correctly states that indentation folding is enabled; the plist still parses successfully.
- `todo.md`, `plan_syntax.md`, and `package-content.md` reflect committed/user-confirmed evidence and the full fixture inventory.
- Stale `diff` and deleted-`HANDOFF` instructions were removed from the qloc syntax comment and two fixture headers.

## S-14 Baseline

- S-14 is committed as `0821e87` and confirmed complete by the user.
- Local declaration regions now stop at `separator.begin()`, so loop-local variables adjacent to `=`, `while`, or `}` are not truncated.
- Malformed `local a = ` is invalid and creates no local declaration region.
- Nameless-view new-location completion and the separate new-game command/template path are covered by isolated UI regressions and live confirmation.
- The corrected primary qsps/qloc fixtures, unmatched-quote boundaries, and local/global highlighting are part of the confirmed S-14 result.

## Architecture Invariants

- `qsp_base.sublime-syntax` remains the hidden shared location-body syntax (`source.qsp.base`).
- `qsp.sublime-syntax` owns real qsps location boundaries and inter-location text (`source.qsp`).
- `qsp.qloc.sublime-syntax` represents one location body (`source.qsp.qloc`, a child of `source.qsp`).
- `qspdocs` is defined in the base but included only by `qsp.sublime-syntax#gametext`; qloc body lines remain ordinary body comments/code.
- Strings and comments shield their contents from structural rules.
- Plain and braced body modes remain distinct; generated contexts are never edited manually.
- Existing `avs_*`, `callable_locs.qsp`, `label_to_jump.qsp`, and location meta-scopes remain stable for consumers.
- S-12 policy remains intact: bare required location calls (`GOTO`/`GT`/`XGOTO`/`XGT`/`GOSUB`/`GS`) and `JUMP` are syntax-invalid; empty parentheses and full builtin arity remain analyzer-owned.

## Validation

Completed:

```powershell
python -B _disdocs/syntax_highlighting/check_all.py
python -B _disdocs/syntax_highlighting/check_syntax_asserts.py
python -B _disdocs/techdoc/test_core_logic.py
python -B _disdocs/techdoc/test_tool_settings.py
python -B _examples/.tests/_pp_nesting_test.py
git diff --check
```

- `check_all.py`: `RESULT: PASS`; S-14 local declaration contract passes 10 cases, S-13 integration contract passes 19 checks, 17 plain/braced pairs match, and all 26 braced twins are current.
- `check_syntax_asserts.py`: 11 files checked, 0 problems. Informational warnings remain only for intentional inter-location targets.
- `test_core_logic.py`: 22 tests passed.
- `test_tool_settings.py`: 53 tests passed, 1 skipped.
- `_pp_nesting_test.py`: nesting tests 1–4 passed.
- `Fold.tmPreferences`: parsed successfully with `plistlib`.
- `git diff --check`: pass.

## Manual Verification (Completed)

The user confirmed that all checks passed and folding did not change. The checklist used for S-15 was:

1. Run Syntax Test for the installed qsps and qloc fixtures; the 11-fixture inventory is listed in `arch_scope_assertions.md`.
2. Confirm location folding still works and indentation folding remains enabled.
3. Spot-check `source.qsp`, `source.qsp.qloc`, `meta.gametext.qsp`, and representative `avs_*` scopes with `Show Scope Name`.
4. Review the documentation diff for stale two-file, `source.qloc.qsp`, `diff`, and deleted-`HANDOFF` references.

## After S-15

S-15 and the S-01–S-15 syntax repair plan are complete. No open workstream remains in `plan_syntax.md`; the only unchecked syntax TODO entry is the `???` placeholder. Remaining project TODOs in Builder, Converter, Plugin, and other sections are outside this plan. The user owns publication.

Changed files:

- `QSP.sublime-package/Fold.tmPreferences`
- `QSP.sublime-package/qsp.qloc.sublime-syntax`
- `QSP.sublime-package/syntax_test_qsp_loc_end_guard.qsps`
- `QSP.sublime-package/syntax_test_qsp_multiline_headers.qsps`
- `_disdocs/syntax_highlighting/arch_scope_assertions.md`
- `_disdocs/syntax_highlighting/base_structure.md`
- `_disdocs/syntax_highlighting/qoder_st_syntax.md`
- `handoff.md`, `package-content.md`, `plan_syntax.md`, `todo.md`
