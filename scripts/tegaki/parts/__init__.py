"""用意してあるイラスト部品。どれも自作。1 部品 = op の並びを返す関数 1 つ。"""
from ..art import SpecError

REGISTRY = {}     # 名前 -> 関数
NAMES = {}        # 別名 -> 名前
GROUPS = {}       # 分類 -> 名前の並び


def part(group, name, *aliases):
    def deco(fn):
        REGISTRY[name] = fn
        for a in (name,) + aliases:
            NAMES[a] = name
        GROUPS.setdefault(group, []).append((name, aliases[0] if aliases else name))
        return fn
    return deco


def resolve(name):
    return NAMES.get(name)


def build(name, opts, ctx):
    key = resolve(name)
    if key is None:
        raise SpecError(f"部品 \"{name}\" はありません。references/parts.md を見るか、define に自分で描いてください")
    return REGISTRY[key](opts, ctx)


from . import people, animals, characters, things, places  # noqa: E402,F401
