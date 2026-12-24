# -*- coding: utf-8 -*-
"""Blender 4.x / 5.x · 在文本编辑器里按 Alt+P。只调整集合归属，不保存文件。
第一次核对可先把 DRY_RUN 设为 True。输出见「窗口 → 切换系统控制台」。
在多场景工程中，从包含总成的完整场景运行或查看结果。
"""
import re
import unicodedata
import bpy

ROOT_NAME = "V8 | 发动机总成"
SHELL_NAME = "发动机外壳"
DRY_RUN = False
MOVE_FASTENERS = True       # 只处理能确定附属于外壳的紧固件
MOVE_MANIFOLDS = True       # 进排气管、管口、线束及相关附件
KEEP_SHARED_VIEWS = True    # 共享给其他场景的网格放到外壳的共享子集合中
                             # 设为 False 时所有网格直接归到外壳，其他场景可能少件


def norm(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return re.sub(r"[\W_]+", "", text)


def walk(root):
    seen, stack = set(), [root]
    while stack:
        col = stack.pop()
        if col in seen:
            continue
        seen.add(col)
        yield col
        stack.extend(col.children)


def one(items, label):
    matches = list(items)
    if len(matches) > 1:
        raise RuntimeError("存在多个候选集合，请先确认名称 " + label)
    return matches[0] if matches else None


# 只消去完整的壳体词组，再查保护词。例如「活塞_气门室盖」仍因含活塞而保留。
EXCEPTIONS = (
    "曲轴箱", "曲轴前盖", "曲轴后盖", "曲轴端盖",
    "气门室盖", "气门室罩", "气门罩盖", "气门罩", "气门盖", "气门外罩", "气门室外壳",
    "凸轮轴罩", "凸轮轴端盖", "凸轮轴后盖", "凸轮轴盖", "凸轮轴外壳",
    "valvecover", "valvechambercover", "valvehousing", "camshaftcover",
    "camshafthousing", "crankshafthousing", "crankshaftcover",
)
PROTECTED = (
    "活塞", "连杆", "曲轴", "曲柄", "凸轮轴", "气门", "飞轮", "正时皮带",
    "皮带", "齿带", "传动带", "链条", "正时链", "齿轮", "齿圈", "带轮", "链轮",
    "正时轮", "同步轮", "惰轮", "张紧轮", "挺柱", "摇臂", "轴瓦", "气环", "油环",
    "piston", "conrod", "rod", "crankshaft", "camshaft", "valve", "flywheel",
    "belt", "gear", "timingchain", "chain", "pulley", "sprocket", "tappet", "rockerarm",
)
CASES = (
    "缸体", "缸盖", "气缸盖", "汽缸盖", "缸套", "缸筒", "缸孔", "缸垫", "油底壳", "油底殼",
    "油底盘", "油槽盖", "罩", "外壳", "壳体", "盖板", "前端盖", "正时底板",
    "凸轮后盖", "机油盖", "泵壳", "发动机盖", "crankcase", "block", "oilpan",
    "sump", "cylinderhead", "cylhead", "cylinderliner", "cylindersleeve",
    "cylinderbarrel", "cover", "housing", "casing", "shroud", "camcase",
)
PIPES = (
    "排气歧管", "排气支管", "排气法兰", "排气口套管", "集气管", "排气出口",
    "进气歧管", "进气弯管", "进气法兰", "进气喇叭口", "进气腔", "排气管",
    "exhaustmanifold", "intakemanifold", "inletmanifold", "exhaustheader",
    "exhaustpipe", "intakerunner", "intakeplenum",
)
SCREWS = ("螺栓", "螺丝", "螺钉", "螺母", "平垫圈", "内六角", "铆钉",
          "bolt", "screw", "washer", "fastener")
# 这些通用名称只能结合本工程的集合名使用，不匹配整个场景中的同名零件。
BANK_TRIM = (
    "水堵", "封边", "结合面", "凸轮床", "密封垫", "端面", "端轴座", "紧固耳",
    "密封胶圈", "抛光凸纹", "脊线", "铭牌", "饰纹", "机油口", "防滑滚花",
    "点火", "瓷套", "高压帽", "接线端", "火花塞", "电极",
)
FIXED_GROUPS = ("活塞和连杆", "双凸轮轴与气门", "飞轮与正时传动",
                "曲柄连杆配气与正时", "曲轴与连杆特写")


def any_in(s, terms):
    return any(k in s for k in terms)


def inner(s):
    for k in EXCEPTIONS:
        s = s.replace(k, "")
    return any_in(s, PROTECTED)


def casing(s):
    return any_in(s, CASES + EXCEPTIONS) or (MOVE_MANIFOLDS and any_in(s, PIPES))


def classify(obj, sources):
    name = norm(obj.name)
    groups = [norm(c.name) for c in sources]
    def in_group(*terms):
        return any(any_in(s, terms) for s in groups)

    if obj.library or obj.override_library or any(c.library or c.override_library for c in sources):
        return False, "链接库或库覆盖"
    if in_group(*FIXED_GROUPS):
        return False, "内部机构集合"
    node = obj
    shell_parent = False
    while node:
        s = norm(node.name)
        if inner(s):
            return False, "自身或父级为保护件"
        if node.animation_data or node.constraints:
            return False, "自身或父级有动画或约束"
        if node != obj and casing(s):
            shell_parent = True
        node = node.parent

    bank = in_group("缸体缸盖与点火")
    lower = in_group("缸体油底壳及飞轮")
    front = in_group("双列正时系统及凸轮轴齿轮")
    center = in_group("中央盖板及冷却管路")
    exhaust = in_group("排气歧管及集气管")
    intake = in_group("八联独立节气门")
    accessory = in_group("附件传动水泵")
    if any_in(name, SCREWS):
        if not MOVE_FASTENERS:
            return False, "紧固件开关关闭"
        # 这两组混有飞轮、带轮及其紧固件。只选取已知壳体安装面附近的紧固件。
        # 坐标仅用于这套 V8 的混合集合，单位为 Blender 默认的米。
        x, y, z = obj.location
        known = (bank or center or (lower and abs(x) <= .231 and abs(y) >= .08 and 0 < z < .150)
                 or (front and (.230 <= x <= .245 or (-.255 <= x <= -.215 and z > .33)))
                 or (accessory and .095 <= x <= .250 and .07 < z < .400)
                 or (MOVE_MANIFOLDS and (exhaust or intake)))
        plain = any(casing(g) and not inner(g) and not any_in(g, ("正时", "传动", "timing"))
                    for g in groups)
        ok = casing(name) or shell_parent or known or plain
        return ok, "外壳紧固件" if ok else "紧固件归属不明确"
    if casing(name):
        return True, "壳体或歧管"
    if (bank and any_in(name, BANK_TRIM)
        or lower and any_in(name, ("结合面", "轴承座加强筋", "主油路"))
        or front and any_in(name, ("前盖铸造筋", "封盖"))
        or center and any_in(name, ("谷盖前板", "中央铭牌"))
        or accessory and any_in(name, ("定子铜线", "散热格栅", "整流器后盖", "发电机拉杆",
                                       "接线端子", "发电机支架", "空调压缩机", "压缩机散热筋", "压缩机支架"))):
        return True, "固定壳体附件"
    if MOVE_MANIFOLDS and (exhaust or intake or center or (bank and "根部焊缝" in name)):
        return True, "管路附件"
    return False, "未匹配，保留"


def run():
    if bpy.context.mode != 'OBJECT':
        raise RuntimeError("请切换到物体模式后再运行。")
    pool = [c for c in bpy.data.collections if norm(c.name) == norm(ROOT_NAME)]
    active = set(walk(bpy.context.scene.collection))
    root = one((c for c in pool if c in active), ROOT_NAME) or one(pool, ROOT_NAME)
    if not root:
        raise RuntimeError("没有找到 " + ROOT_NAME)
    if root.library or root.override_library:
        raise RuntimeError("总成集合为库链接或覆盖，请在本地可编辑工程中运行。")
    tree = set(walk(root))
    target = one((c for c in bpy.data.collections if c.name == SHELL_NAME), SHELL_NAME)
    if target:
        if target.library or target.override_library or root in set(walk(target)):
            raise RuntimeError("外壳集合不可编辑或可能形成循环。")
        if target not in tree and (target.objects or target.children or target.users):
            raise RuntimeError("其他位置已有同名集合，请先确认归属，未修改工程。")
    existing = set(walk(target)) if target else set()
    plan, kept, moved, skipped = [], [], [], []
    # 快照去重，防止遍历过程中 unlink 跳过物体。
    for obj in sorted(list(root.all_objects), key=lambda ob: ob.name.casefold()):
        if obj.type != 'MESH':
            skipped.append((obj.name, obj.type))
            continue
        sources = tuple(obj.users_collection)
        if len(sources) == 1 and sources[0] in existing:
            kept.append((obj.name, "已归入外壳"))
            continue
        ok, why = classify(obj, sources)
        if ok:
            plan.append((obj, sources))
        else:
            kept.append((obj.name, why))

    # 某些零件还被单独的剖视场景引用。只共享相关子集，避免整个外壳出现在剖视中。
    peers = []
    if KEEP_SHARED_VIEWS:
        for sc in bpy.data.scenes:
            if root not in set(walk(sc.collection)):
                peers.append((sc, set(sc.objects)))
    created, links, edits, detached = [], [], [], []
    destinations = {}
    try:
        if not DRY_RUN:
            if target is None:
                target = bpy.data.collections.new(SHELL_NAME)
                created.append(target)
            if target not in list(root.children):
                root.children.link(target)
                links.append((root, target))
            # 避免同一外壳在总成内出现两条显示路径。
            for old in tree - {root}:
                if target in list(old.children):
                    old.children.unlink(target)
                    detached.append(old)
        for obj, sources in plan:
            if DRY_RUN:
                print("[拟移动]", obj.name)
                continue
            shared = tuple(sc for sc, members in peers if obj in members)
            dest = target
            if shared:
                if shared not in destinations:
                    sub = next((c for c in target.children
                                if c.get("v8_shell_shared") and
                                tuple(sc for sc, _ in peers if c in list(sc.collection.children)) == shared), None)
                    if sub is None:
                        sub = bpy.data.collections.new("外壳共享 · " + " + ".join(sc.name for sc in shared))
                        sub["v8_shell_shared"] = True
                        created.append(sub)
                        for host in [target] + [sc.collection for sc in shared]:
                            host.children.link(sub)
                            links.append((host, sub))
                    destinations[shared] = sub
                dest = destinations[shared]
            edits.append((obj, sources, dest))
            for old in sources:
                old.objects.unlink(obj)
            dest.objects.link(obj)
            moved.append(obj.name)
    except Exception:
        # 恢复原有的全部集合链接，不改变父级、物体数据、修改器或动画。
        for obj, sources, dest in reversed(edits):
            for old in sources:
                if obj.name not in old.objects:
                    old.objects.link(obj)
            if dest not in sources and obj.name in dest.objects:
                dest.objects.unlink(obj)
        for old in detached:
            old.children.link(target)
        for host, child in reversed(links):
            host.children.unlink(child)
        for col in reversed(created):
            bpy.data.collections.remove(col)
        raise

    print("\n==========", root.name, "/", SHELL_NAME, "==========")
    if DRY_RUN:
        print("预览模式，拟移动网格数", len(plan))
    print("成功移动网格数", len(moved))
    for name in moved:
        print("[移动]", name)
    print("未移动网格数", len(kept))
    for name, reason in kept:
        print("[保留]", name, "—", reason)
    print("总计检查网格", len(plan) + len(kept), "。非网格物体未处理。")
    for name, kind in skipped:
        print("[跳过]", name, "—", kind)
    if root not in active:
        print("当前场景没有总成，请在含总成的完整场景查看外壳集合。")
    return moved, kept


if __name__ == "__main__":
    run()
