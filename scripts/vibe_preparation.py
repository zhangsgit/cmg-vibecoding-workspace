"""静态核验内部集成与人工验收产物；不编译、不导入、不执行任务代码。"""
from __future__ import annotations

from pathlib import Path
import re


def _entry_file(root: Path, value: str, suffix: str, repos: list[str], context: str, issues: list[str]):
    """只接受workspace验收目录或任务明确列出的本地业务测试源，拒绝越界及符号链接。"""
    filename, separator, target = value.partition('#')
    path = Path(filename)
    allowed = bool(path.parts and (path.parts[0] == 'acceptance' or
        len(path.parts) > 2 and path.parts[0] == 'repos' and path.parts[1] in repos))
    if (not separator or not target or not allowed or path.is_absolute() or '..' in path.parts
            or '\\' in filename or any(ord(c) < 32 for c in filename) or path.suffix != suffix):
        issues.append(f'{context} 须引用实际{suffix}文件#入口，路径限acceptance/或本任务业务仓库')
        return None
    try:
        workspace = root.resolve()
        current = workspace
        for part in path.parts:
            current /= part
            if current.is_symlink():
                raise ValueError('入口路径不接受符号链接')
        if not current.resolve(strict=True).is_relative_to(workspace) or not current.is_file():
            raise ValueError('入口不是workspace内的文件')
        return current.read_text(encoding='utf-8'), target
    except (OSError, ValueError, RuntimeError) as exc:
        issues.append(f'{context} 入口不可用：{exc}')
        return None


def _java_mask(source: str) -> str:
    """以空格屏蔽Java注释、字符串和字符，保留行和花括号位置供静态定位。"""
    token = re.compile(r'//[^\n]*|/\*[\s\S]*?\*/|"""[\s\S]*?"""|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'')
    masked = token.sub(lambda match: re.sub(r'[^\n]', ' ', match[0]), source)
    # @ValueSource等注解的数组花括号不属于类/方法结构。
    return re.sub(r'(@[\w$.]+\s*\()([^)]*)(\))',
                  lambda match: match[1] + match[2].replace('{', ' ').replace('}', ' ') + match[3], masked)


def _closing_brace(source: str, opening: int) -> int:
    depth = 0
    for index in range(opening, len(source)):
        if source[index] == '{':
            depth += 1
        elif source[index] == '}':
            depth -= 1
            if depth == 0:
                return index
    return -1


def java_entry(root: Path, value: str, repos: list[str], context: str, issues: list[str]) -> None:
    """核对精确类、JUnit方法及明显占位；行为覆盖仍由评审和实际执行确认。"""
    found = _entry_file(root, value, '.java', repos, context, issues)
    if found is None:
        return
    original, target = found
    if not re.fullmatch(r'(?:[A-Za-z_$][\w$]*\.)+[A-Za-z_$][\w$]*', target):
        issues.append(f'{context} Java入口须为Class.method')
        return
    class_name, method = target.rsplit('.', 1)
    class_name = class_name.rsplit('.', 1)[-1]
    source = _java_mask(original)
    declaration = re.search(r'\bclass\s+' + re.escape(class_name) + r'\b[^{}]*\{', source)
    if declaration is None:
        issues.append(f'{context} 找不到Java类 {class_name}')
        return
    opening = source.index('{', declaration.start())
    closing = _closing_brace(source, opening)
    if closing < 0:
        issues.append(f'{context} Java类花括号不完整')
        return
    class_prefix = source[max(0, source.rfind('}', 0, declaration.start()) + 1):declaration.start()]
    class_body = source[opening + 1:closing]
    candidates = re.finditer(r'\b' + re.escape(method) + r'\s*\([^;{}]*\)\s*(?:throws\s+[\w\s,.<>]+)?\{', class_body)
    # 只接受目标类直接声明的方法，不能借嵌套类或其他方法中的名字通过。
    match = next((candidate for candidate in candidates
                  if class_body[:candidate.start()].count('{') == class_body[:candidate.start()].count('}')), None)
    if match is None:
        issues.append(f'{context} 找不到Java测试方法 {class_name}.{method}')
        return
    start = class_body.index('{', match.start())
    end = _closing_brace(class_body, start)
    prefix_start = max(class_body.rfind('}', 0, match.start()), class_body.rfind(';', 0, match.start())) + 1
    prefix = class_body[prefix_start:match.start()]
    body = class_body[start + 1:end]
    if not re.search(r'@(?:[\w$.]+\.)?(?:Test|ParameterizedTest|RepeatedTest|TestFactory|TestTemplate)\b', prefix):
        issues.append(f'{context} {class_name}.{method} 缺少JUnit测试注解')
    if re.search(r'@(?:[\w$.]+\.)?Disabled\b', class_prefix + prefix) or re.search(r'\b(?:assumeTrue|assumeFalse|assumingThat)\s*\(', body):
        issues.append(f'{context} {class_name}.{method} 被禁用或跳过，不能算准备完成')
    compact = re.sub(r'\s+', '', body)
    if (not compact or compact in (';', 'return;', 'assertTrue(true);', 'assertEquals(true,true);')
            or re.fullmatch(r'thrownew(?:UnsupportedOperationException|NotImplementedException)\([^;]*\);', compact)):
        issues.append(f'{context} {class_name}.{method} 仍是空实现或占位测试')


def manual_entry(root: Path, value: str, context: str, issues: list[str]) -> None:
    """人工验收也必须有实际Markdown场景及可重复步骤，不能只有自由文本入口。"""
    found = _entry_file(root, value, '.md', [], context, issues)
    if found is None:
        return
    text, target = found
    text = re.sub(r'<!--.*?-->|^```[^\n]*\n.*?^```[^\n]*$', '', text, flags=re.M | re.S)
    headings = list(re.finditer(r'^(#{1,6})\s+(.+)$', text, re.M))
    selected = None
    for index, heading in enumerate(headings):
        if re.fullmatch(re.escape(target) + r'(?:[：: \t].*)?', heading[2]):
            end = next((other.start() for other in headings[index + 1:] if len(other[1]) <= len(heading[1])), len(text))
            selected = text[heading.end():end]
            break
    if selected is None:
        issues.append(f'{context} 人工步骤文件缺少场景标题 {target}')
    elif (len(re.findall(r'^\s*\d+[.)、]\s+\S', selected, re.M)) < 2
            or re.search(r'实施时(?:再)?(?:补|准备)|待补充|TODO', selected, re.I)):
        issues.append(f'{context} 人工场景须提前写好可重复的操作和结果核对步骤，不能留待实施补充')


def internal_entries(root: Path, value: str, repos: list[str], context: str, python_checker, issues: list[str]) -> None:
    """逐项核验补充内部入口，禁止存在一个驱动就掩盖其引用的缺失测试。"""
    entries = [entry.strip().strip('`') for entry in re.split(r'[；;\n]+', value) if entry.strip()]
    if not entries:
        issues.append(f'{context} 缺少内部测试入口；须引用已编写的实际用例')
    for entry in entries:
        if entry.partition('#')[0].endswith('.java'):
            java_entry(root, entry, repos, context, issues)
        elif entry.partition('#')[0].endswith('.py'):
            python_checker(root, entry, context, issues)
        else:
            issues.append(f'{context} 内部测试入口须为实际.java或.py文件#测试方法')
