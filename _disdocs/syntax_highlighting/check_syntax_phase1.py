# -*- coding: utf-8 -*-
"""Контроль Фаз рефакторинга: YAML-load (с запретом ДУБЛИКАТОВ ключей),
резолв include/push, баланс скобок regex, переменные; с Фазы 5 — парность
plain/braced-контейнеров (п.5.1); с шага 4 — дрейф сгенерированного региона
braced-двойников (gen_braced.py)."""
import ast, json, yaml, re, sys, os


class StrictLoader(yaml.SafeLoader):
    """SafeLoader, падающий на дубликатах ключей.

    PyYAML молча оставляет ПОСЛЕДНИЙ ключ, а Sublime — первый: дубль в
    `contexts:` молча меняет подсветку в зависимости от парсера. Ловить такое
    надо здесь, а не глазами.
    """


def _strict_mapping(loader, node, deep=False):
    seen = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in seen:
            raise yaml.constructor.ConstructorError(
                None, None, 'дубликат ключа %r' % (key,), key_node.start_mark)
        seen[key] = loader.construct_object(value_node, deep=deep)
    return seen


StrictLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _strict_mapping)

# репозиторий = на 2 уровня выше этого файла; при копировании скрипта в другое
# место — скорректируйте путь относительно файла (или запустите с --root <путь>)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if '--root' in sys.argv:
    ROOT = sys.argv[sys.argv.index('--root') + 1]
BASE_DIR = os.path.join(ROOT, 'QSP.sublime-package') + '/'
FILES = {'base': 'qsp_base.sublime-syntax',
         'qsps': 'qsp.sublime-syntax',
         'qloc': 'qsp.qloc.sublime-syntax'}

data = {}
for k, f in FILES.items():
    with open(BASE_DIR + f, encoding='utf-8') as fh:
        txt = fh.read()
    data[k] = yaml.load(txt.replace('%YAML 1.2', ''), Loader=StrictLoader)
    data[k]['_txt'] = txt
    print(f + ': YAML load OK')

def collect_refs(node, used):
    if isinstance(node, dict):
        for key, val in node.items():
            if key in ('include', 'push'):
                vals = val if isinstance(val, list) else [val]
                for item in vals:
                    if isinstance(item, str) and 'Packages/' not in item:
                        used.add(item)
            elif key == 'embed' and isinstance(val, str) and 'Packages/' not in val:
                used.add(val)
            collect_refs(val, used)
    elif isinstance(node, list):
        for it in node:
            collect_refs(it, used)

ok = True
for k, f in FILES.items():
    d = data[k]
    ctx = dict(data['base']['contexts']) if d.get('extends') else {}
    ctx.update(d.get('contexts', {}))
    defined = set(ctx)
    used = set()
    collect_refs(d.get('contexts', []), used)
    # прототип тоже ссылается
    local_missing = set()
    for u in used:
        base_only = data['base'].get('contexts', {})
        target = ctx.get(u) or base_only.get(u)
        if isinstance(target, list):
            sub = set()
            collect_refs(target, sub)
            local_missing |= {s for s in sub if s not in defined}
    missing = {u for u in used if u not in defined} | local_missing
    print('%s: local=%d pool=%d refs=%d MISSING=%s'
          % (f, len(d.get('contexts', {})), len(defined), len(used),
             sorted(missing) if missing else 'none'))
    if missing:
        ok = False

def brace_balance(pattern, name):
    """Проверка баланса ( ) внутри regex с учётом экранирования и классов."""
    depth, i, in_class = 0, 0, False
    s = pattern
    while i < len(s):
        c = s[i]
        if c == '\\':
            i += 2
            continue
        if in_class:
            if c == ']':
                in_class = False
        elif c == '[':
            in_class = True
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth < 0:
                return 'extra ) at %d in %s' % (i, name)
        i += 1
    if depth != 0:
        return 'unbalanced ( depth=%d in %s' % (depth, name)
    if in_class:
        return 'unclosed [ in %s' % name
    return None

def check_regexes(txt, fname):
    errs = []
    for m in re.finditer(r'^\s*(match|replace|include):\s*(.+)$', txt, re.M):
        val = m.group(2).strip()
        if m.group(1) == 'include':
            continue
        # снять YAML-кавычки
        if len(val) >= 2 and val[0] in '\'"' and val[-1] == val[0]:
            val = val[1:-1]
        elif val.startswith("'") or val.startswith('"'):
            errs.append('open quote line: %s' % val[:40])
            continue
        if val.startswith('- '):
            continue
        e = brace_balance(val, '%s: %s' % (fname, val[:50]))
        if e:
            errs.append(e)
    return errs

for k, f in FILES.items():
    errs = check_regexes(data[k]['_txt'], f)
    # переменные тоже проверим
    for vm in re.finditer(r'^  (\w+): [\'"](.*)[\'"]\s*(?:#.*)?$', data[k]['_txt'], re.M):
        vname, vval = vm.groups()
        if '{{' in vval:
            continue  # шаблоны с подстановками — проверим после раскрутки
        e = brace_balance(vval, '%s@var:%s' % (f, vname))
        if e:
            errs.append(e)
    print('%s: regex brace balance -> %s' % (f, errs if errs else 'OK'))
    if errs:
        ok = False

# S-10: семантика captures заголовков локаций, а не только баланс regex.
location_rule = data['qsps']['contexts']['location_def'][0]
location_re = re.compile(location_rule['match'])
location_cases = [
    ('#name\n', 'name'),
    ('# name\n', 'name'),
    ('#   name\n', 'name'),
    ('#\tname\n', 'name'),
    ('# name   \n', 'name'),
    ('# name   \r\n', 'name'),
    ('#\tname\t\n', 'name'),
    ('# name\x0c\n', 'name'),
    ('# name\x0b\n', 'name'),
    ('# two  words \n', 'two  words'),
    ('#\n', None),
    ('#   \n', None),
    ('#\t\t\n', None),
    ('  # name\n', None),
]
location_errs = []
for raw, want in location_cases:
    match = location_re.search(raw)
    if want is None:
        if match:
            location_errs.append('%r: пустое/с отступом имя принято' % raw)
        continue
    if not match:
        location_errs.append('%r: заголовок не принят' % raw)
        continue
    if match.group(1) != '#' or match.group(2) != want:
        location_errs.append('%r: captures=%r, ожидались #/%r'
                             % (raw, match.groups(), want))
    elif raw[match.start(2):match.end(2)] != want:
        location_errs.append('%r: capture 2 включает лишний whitespace' % raw)

qloc_rule = data['qloc']['contexts']['main'][0]
qloc_re = re.compile(qloc_rule['match'])
qloc_cases = [
    ('# result\n', True),
    ('#   result\n', True),
    ('#\tresult\n', True),
    ('# result   \n', True),
    ('#result = -#result\n', False),
    ('#\n', False),
    ('#   \n', False),
    ('  # result\n', False),
]
for raw, want in qloc_cases:
    if bool(qloc_re.search(raw)) != want:
        location_errs.append('qloc %r: ожидалось совпадение=%r' % (raw, want))

print('location header contracts (S-10): %s'
      % (location_errs or 'OK'))
if location_errs:
    ok = False

# S-14: локальная декларация не должна принимать пробельное «значение» после =.
local_rule = data['base']['contexts']['kw_declarations'][0]
local_pattern = local_rule['match']
for variable in re.findall(r'\{\{(\w+)\}\}', local_pattern):
    local_pattern = local_pattern.replace(
        '{{%s}}' % variable, data['base']['variables'][variable])
# Статический контракт использует ASCII-имена; Onigmo-класс \p{L} здесь не нужен.
local_re = re.compile(local_pattern.replace(r'\p{L}', 'A-Za-z'))
local_fallback_rule = next(
    rule for rule in data['base']['contexts']['kw_declarations']
    if rule.get('scope') == 'invalid.illegal.qsp')
local_fallback_re = re.compile(local_fallback_rule['match'])
local_cases = [
    ('local a\n', True),
    ('local a = 0\n', True),
    ('local a = !x\n', True),
    ('local a, b = 1\n', True),
    ("loop local i=0 while i<arrsize('$log') step i+=1: *pl $log[i]\n", True),
    ('dynamic {local i}\n', True),
    ('local a = \n', False),
    ('local a =\n', False),
    ('local a = \r\n', False),
    ('local a = \t\n', False),
]
local_errs = []
for raw, want in local_cases:
    matched = bool(local_re.search(raw))
    if matched != want:
        local_errs.append('%r: ожидалось совпадение=%r' % (raw, want))
    elif not matched and not local_fallback_re.search(raw):
        local_errs.append('%r: нет invalid fallback' % raw)
print('local declaration contracts (S-14): %s'
      % (local_errs or 'OK (%d cases)' % len(local_cases)))
if local_errs:
    ok = False

# переменные: нет ли висящих {{...}} на несуществующие имена
all_vars = set(data['base'].get('variables', {}))
for k in ('qsps', 'qloc'):
    all_vars |= set(data[k].get('variables', {}))
used_tpl = set()
for k, f in FILES.items():
    used_tpl |= set(re.findall(r'\{\{(\w+)\}\}', data[k]['_txt']))
undef = sorted(used_tpl - all_vars)
unused = sorted(all_vars - used_tpl)
print('declared vars:', len(all_vars), '| undefined {{refs}}:', undef or 'none',
      '| declared-but-unused:', unused or 'none')
if undef or unused:
    ok = False

# S-13: versioned builtins must agree across syntax, PEG, completions and tips.
def completion_triggers(filename):
    with open(os.path.join(ROOT, 'QSP.sublime-package', 'Completions', filename),
              encoding='utf-8') as fh:
        # Sublime completion files allow a trailing comma before the final bracket.
        payload = json.loads(re.sub(r',(\s*[}\]])', r'\1', fh.read()))
    return {item['trigger'].lower() for item in payload['completions']}


def tip_values():
    path = os.path.join(ROOT, 'QSP.sublime-package', 'qSpy', 'const.py')
    with open(path, encoding='utf-8') as fh:
        tree = ast.parse(fh.read(), filename=path)
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if any(isinstance(target, ast.Name) and target.id == '_t'
               for target in node.targets):
            return {key.value.lower(): value.value
                    for key, value in zip(node.value.keys, node.value.values)
                    if isinstance(key, ast.Constant)
                    and isinstance(key.value, str)
                    and isinstance(value, ast.Constant)
                    and isinstance(value.value, str)}
    raise RuntimeError('QSP_CMD_TIPS source dict _t not found')


peg_path = os.path.join(ROOT, '_disdocs', 'syntax_highlighting', 'qsp_grammar.peg')
peg_available = os.path.isfile(peg_path)
if peg_available:
    with open(peg_path, encoding='utf-8') as fh:
        peg_text = fh.read()
    statement_names_text = re.search(
        r'^\s*statementName\s*=(.*?)(?=^\s*functionName\s*=)',
        peg_text, re.M | re.S).group(1)
    function_names_text = re.search(
        r'^\s*functionName\s*=(.*?)(?=^\})', peg_text, re.M | re.S).group(1)
    peg_statements = set(re.findall(r'"([^"]+)"', statement_names_text))
    peg_functions = set(re.findall(r'"([^"]+)"', function_names_text))
else:
    peg_statements = set()
    peg_functions = set()
statement_completions = completion_triggers('QSP-statements.sublime-completions')
function_completions = completion_triggers('QSP-functions.sublime-completions')
tips = tip_values()


def syntax_has(variable, name):
    pattern = data['base']['variables'][variable]
    return re.search(r'(?i)(?<!\w)%s(?!\w)' % re.escape(name), pattern) is not None


def declaration_has(name):
    for rule in data['base']['contexts']['kw_declarations']:
        if rule.get('scope') != 'keyword.declaration.variables.qsp':
            continue
        pattern = rule.get('match', '')
        if re.search(r'(?i)(?<!\w)%s(?!\w)' % re.escape(name), pattern):
            return True
    return False


integration_checks = [
    ('target version header',
     'Quest Soft Player 5.9.6+ Language' in data['qsps']['_txt']),
    ('alias declaration syntax', declaration_has('alias')),
    ('alias excluded from ordinary statements',
     not syntax_has('kw_statements', 'alias')),
    ('alias statement completion', 'alias' in statement_completions),
    ('alias tip', 'alias' in tips),
    ('insvar syntax', syntax_has('kw_statements', 'insvar')),
    ('insvar statement completion', 'insvar' in statement_completions),
    ('insvar tip', 'insvar' in tips),
    ('arrkey syntax', syntax_has('functions_string', 'arrkey')),
    ('arrkey function completion', 'arrkey' in function_completions),
    ('arrkey tip', '$arrkey' in tips),
    ('cmdclr statement completion', 'cmdclr' in statement_completions),
    ('exec statement syntax', syntax_has('kw_statements', 'exec')),
    ('exec statement completion', 'exec' in statement_completions),
    ('exec dual-semantics tip',
     'EXEC(' in tips.get('exec', '') and 'EXEC:' in tips.get('exec', '')),
]
if peg_available:
    integration_checks.extend([
        ('alias PEG statement', 'alias' in peg_statements),
        ('insvar PEG statement', 'insvar' in peg_statements),
        ('arrkey PEG function', 'arrkey' in peg_functions),
        ('exec PEG statement', 'exec' in peg_statements),
    ])
integration_errs = [name for name, passed in integration_checks if not passed]
print('builtin integration contract (S-13): %s%s'
      % ('OK (%d checks)' % len(integration_checks) if not integration_errs
         else 'FAIL: ' + ', '.join(integration_errs),
         '' if peg_available else '; external PEG reference absent, skipped'))
if integration_errs:
    ok = False

# # # ------- Фаза 5, п.5.1: синхрон-контракт plain/braced ------- # # #
# С ШАГА 4 (P0, вариант A) braced-двойники НЕ пишутся руками: они генерируются
# скриптом gen_braced.py в guarded-регион qsp_base и проверяются ниже отдельным
# drift-check (регион == перегенерация из plain). Проверка парности оставлена
# как вторая линия защиты: она сверяет уже СГЕНЕРИРОВАННЫЕ двойники с plain
# посериализованно (ловит порчу региона руками и ошибки самого генератора).
PAIRS = ['multiline_actions', 'multiline_loop', 'multiline_conditions',
         'multiline_actions_else', 'multiline_actions_elseif',
         # Фаза 8: расширено на тела и pending-состояния, вынесенные в Фазе 7
         # (раньше их парность не проверялась вовсе) — тот же критерий:
         # отличие только суффикс '_braced' у include/push.
         'multiline_actions_body', 'multiline_conditions_body',
         'multiline_loop_body', 'multiline_elseif_body',
         'multiline_act_pending', 'multiline_if_pending',
         'multiline_loop_pending', 'multiline_loop_pending_prewhile',
         'multiline_elseif_pending',
         # фикс `else !коммент` (1g): тело многострочного else вынесено в
         # именованные контексты (нужны для push двух контекстов в arm'е).
         'else_body_block',
         # 1j: мёртвый регион однострочных else/elseif = многострочный
         # комментарий (хвост строки else/elseif выделяется
         # location_body[_braced]).
         'else_dead_line', 'elseif_dead_line']

def strip_braced_suffix(rules):
    """Копия правил, у include/push срезан хвост '_braced' (рекурсивно)."""
    cut = lambda x: x[:-len('_braced')] if isinstance(x, str) \
        and x.endswith('_braced') else x
    out = []
    for r in rules:
        if not isinstance(r, dict):
            out.append(r)
            continue
        r2 = dict(r)
        for key in ('include', 'push'):
            if key not in r2:
                continue
            v = r2[key]
            if isinstance(v, str):
                r2[key] = cut(v)
            elif isinstance(v, list):
                # элементы списка: строки (имена контекстов) режем напрямую,
                # словари (вложенные правила) — рекурсивно тем же проходом
                r2[key] = [cut(x) if isinstance(x, str) else
                           strip_braced_suffix([x])[0] if isinstance(x, dict) else x
                           for x in v]
        out.append(r2)
    return out

pair_errs = []
base_ctx = data['base']['contexts']
for name in PAIRS:
    plain, braced = base_ctx.get(name), base_ctx.get(name + '_braced')
    if plain is None or braced is None:
        pair_errs.append('%s: пара отсутствует' % name)
        continue
    if len(plain) != len(braced):
        pair_errs.append('%s: разное число правил (%d vs %d)'
                         % (name, len(plain), len(braced)))
        continue
    n_braced = strip_braced_suffix(braced)
    if yaml.safe_dump(plain, sort_keys=True) != yaml.safe_dump(n_braced, sort_keys=True):
        for i, (p, b) in enumerate(zip(plain, n_braced)):
            if yaml.safe_dump(p, sort_keys=True) != yaml.safe_dump(b, sort_keys=True):
                pair_errs.append('%s: правило #%d расходится' % (name, i))
print('braced pairing (5.1): %s'
      % (pair_errs if pair_errs
         else 'OK (%d пар), отличия — только суффикс _braced у include/push'
              % len(PAIRS)))
if pair_errs:
    ok = False

# # # ------- шаг 4: braced-слой ГЕНЕРИРУЕТСЯ (gen_braced.py) ------- # # #
# Двойники живут в guarded-регионе qsp_base (@begin/@end-generated) и обязаны
# побайтно совпадать с перегенерацией из plain-контекстов (маркер
# `# @braced: auto`). Дрейф = правка plain без `--write` или правка региона
# руками. Комментарии в регион не копируются, поэтому сверка — по правилам.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_braced
if not gen_braced.do_check(BASE_DIR + FILES['base']):
    ok = False

print('RESULT:', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
