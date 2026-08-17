#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
文件夹与文件分级编号重命名工具（增强版）
- 自动识别已编号条目（如“1-1 项目A”），跳过重命名
- 仍递归进入已编号文件夹处理未编号内容
- 支持两种模式：
  1) 简易模式：全局或逐层快速（仅提示前5项，不预览确认）
  2) 复杂模式：逐层详细列出所有子项，输入关键词后预览所有改名结果，确认后执行
- 关键词输入使用空格分隔（多个关键词用空格隔开）
- 确认操作时直接按回车即视为确认（yes）
用法：python rename.py [根目录路径]
"""

import os
import sys
import re


def natural_key(text):
    """自然排序键：数字部分转为整数，字母部分转为小写"""
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r'(\d+)', text)]


def get_priority_and_key(name, keywords):
    """
    返回 (优先级索引, 自然排序键)
    优先级索引：匹配的第一个关键词在列表中的位置（0开始），若未匹配则为 len(keywords)
    """
    lower_name = name.lower()
    for idx, kw in enumerate(keywords):
        if kw.lower() in lower_name:
            return (idx, natural_key(name))
    return (len(keywords), natural_key(name))


def sort_entries(entries, keywords):
    """根据关键词列表和自然排序对条目列表进行排序"""
    if keywords:
        entries.sort(key=lambda x: (get_priority_and_key(x, keywords)[0], natural_key(x)))
    else:
        entries.sort(key=natural_key)
    return entries


def extract_number(name):
    """
    从名称开头提取编号（格式：数字-数字-...），返回编号字符串或None。
    例如 "1-2-3 项目" -> "1-2-3"；"项目" -> None
    """
    match = re.match(r'^(\d+(?:-\d+)+)', name)
    if match:
        return match.group(1)
    return None


def display_all_entries(root_path, entries, dirs_skip, dirs_to_rename, files_to_rename):
    """复杂模式下显示当前目录的所有子项及状态"""
    print(f"\n当前目录：{root_path}")
    print("子项列表：")
    # 收集所有条目并分类显示
    all_items = []
    for e in entries:
        if e in dirs_to_rename:
            status = "未编号(将改名)"
        elif e in [d[0] for d in dirs_skip]:
            status = "已编号(跳过)"
        elif e in files_to_rename:
            status = "未编号(将改名)"
        else:
            # 已编号文件
            status = "已编号(跳过)"
        all_items.append((e, status))
    # 按类型分组显示
    folders = [item for item in all_items if os.path.isdir(os.path.join(root_path, item[0]))]
    files = [item for item in all_items if not os.path.isdir(os.path.join(root_path, item[0]))]
    if folders:
        print("  文件夹：")
        for name, status in folders:
            print(f"    {name}  [{status}]")
    if files:
        print("  文件：")
        for name, status in files:
            print(f"    {name}  [{status}]")
    print()


def preview_renames(rename_plan):
    """显示将要重命名的预览列表"""
    if not rename_plan:
        print("  无未编号条目，无需改名。")
        return
    print("  以下未编号条目将被重命名：")
    for old, new in rename_plan:
        print(f"    {old} -> {new}")


def collect_renames(root_path, prefix_base, start_num,
                    global_keywords=None, ask_per_level=False,
                    include_files=True, complex_mode=False):
    """
    递归收集所有需要重命名的文件夹和文件（跳过已编号的）。
    返回列表 [(old_path, new_path), ...] 按深度优先（子目录在前，当前在后）
    """
    renames = []
    try:
        entries = os.listdir(root_path)
    except PermissionError:
        print(f"警告：无权限访问目录 {root_path}，跳过")
        return renames
    except OSError as e:
        print(f"警告：读取目录 {root_path} 失败：{e}，跳过")
        return renames

    # 分离文件夹和文件，并区分是否已编号
    dirs_to_rename = []      # 未编号的文件夹（需要重命名）
    dirs_skip = []           # 已编号的文件夹（只递归，不重命名）
    files_to_rename = []     # 未编号的文件（需要重命名）

    for e in entries:
        full = os.path.join(root_path, e)
        if os.path.isdir(full):
            num = extract_number(e)
            if num is None:
                dirs_to_rename.append(e)
            else:
                dirs_skip.append((e, num))
        else:
            num = extract_number(e)
            if num is None:
                if include_files:
                    files_to_rename.append(e)
            # 已编号文件忽略

    # ========== 复杂模式：详细交互 ==========
    if complex_mode:
        # 先检查是否有未编号条目，若无则直接递归处理已编号子目录
        if not dirs_to_rename and not files_to_rename:
            # 无需改名，但需递归进入已编号子目录
            for dirname, num in dirs_skip:
                old_path = os.path.join(root_path, dirname)
                deeper = collect_renames(
                    old_path,
                    num + "-", 1,
                    global_keywords, ask_per_level,
                    include_files=True,
                    complex_mode=True
                )
                renames.extend(deeper)
            return renames

        # 显示所有条目（包括已编号）
        display_all_entries(root_path, entries, dirs_skip, dirs_to_rename, files_to_rename)

        # 获取该层关键词（空格分隔）
        keywords_input = input("请输入该层排序关键词（多个用空格分隔，直接回车使用自然排序）：").strip()
        if keywords_input:
            current_keywords = keywords_input.split()  # 按空白字符分割
        else:
            current_keywords = []

        # 排序未编号条目
        sort_entries(dirs_to_rename, current_keywords)
        sort_entries(files_to_rename, current_keywords)

        # 为所有未编号条目分配新名称（预览用）
        rename_plan = []  # (old_name, new_name)
        # 文件夹
        for idx, dirname in enumerate(dirs_to_rename):
            new_number = prefix_base + str(start_num + idx)
            new_name = new_number + " " + dirname
            rename_plan.append((dirname, new_name))
        # 文件（编号接在文件夹之后）
        file_start = len(dirs_to_rename)
        for idx, filename in enumerate(files_to_rename):
            new_number = prefix_base + str(start_num + file_start + idx)
            new_name = new_number + " " + filename
            rename_plan.append((filename, new_name))

        # 预览并确认（回车即确认）
        while True:
            preview_renames(rename_plan)
            confirm = input("\n确认以上重命名操作？(回车=确认, r=重新输入关键词, q=退出程序): ").strip().lower()
            if confirm == '' or confirm == 'y':
                break
            elif confirm == 'r':
                # 重新输入关键词
                keywords_input = input("请输入该层排序关键词（多个用空格分隔，直接回车使用自然排序）：").strip()
                if keywords_input:
                    current_keywords = keywords_input.split()
                else:
                    current_keywords = []
                sort_entries(dirs_to_rename, current_keywords)
                sort_entries(files_to_rename, current_keywords)
                # 重新生成计划
                rename_plan.clear()
                for idx, dirname in enumerate(dirs_to_rename):
                    new_number = prefix_base + str(start_num + idx)
                    new_name = new_number + " " + dirname
                    rename_plan.append((dirname, new_name))
                file_start = len(dirs_to_rename)
                for idx, filename in enumerate(files_to_rename):
                    new_number = prefix_base + str(start_num + file_start + idx)
                    new_name = new_number + " " + filename
                    rename_plan.append((filename, new_name))
                continue
            elif confirm == 'q':
                print("用户退出程序。")
                sys.exit(0)
            else:
                print("无效输入，请输入回车(确认)、r(重新输入)或q(退出)。")

        # 确认后，处理已编号子目录（递归）
        for dirname, num in dirs_skip:
            old_path = os.path.join(root_path, dirname)
            deeper = collect_renames(
                old_path,
                num + "-", 1,
                global_keywords, ask_per_level,
                include_files=True,
                complex_mode=True
            )
            renames.extend(deeper)

        # 处理未编号文件夹：先递归，再添加自身重命名
        for idx, dirname in enumerate(dirs_to_rename):
            old_path = os.path.join(root_path, dirname)
            # 获取该目录的新编号（即 rename_plan 中对应的新名称）
            new_name = rename_plan[idx][1]  # 因为文件夹排在前面
            new_number = new_name.split(' ', 1)[0]  # 提取编号部分
            # 递归处理子目录，前缀为当前新编号+"-"
            deeper = collect_renames(
                old_path,
                new_number + "-", 1,
                global_keywords, ask_per_level,
                include_files=True,
                complex_mode=True
            )
            renames.extend(deeper)
            # 当前文件夹重命名
            new_path = os.path.join(root_path, new_name)
            renames.append((old_path, new_path))

        # 处理未编号文件
        file_start = len(dirs_to_rename)
        for idx, filename in enumerate(files_to_rename):
            old_path = os.path.join(root_path, filename)
            new_name = rename_plan[file_start + idx][1]
            new_path = os.path.join(root_path, new_name)
            renames.append((old_path, new_path))

        return renames

    # ========== 简易模式（原逻辑） ==========
    # 确定当前层的关键词
    current_keywords = None
    if ask_per_level:
        print(f"\n当前目录：{root_path}")
        all_items = dirs_to_rename + [d[0] for d in dirs_skip] + files_to_rename
        display_items = all_items[:5]
        if len(all_items) > 5:
            display_items.append('...')
        if display_items:
            print(f"它的子项有：{', '.join(display_items)}")
        else:
            print("该目录下无子项。")
        keywords_input = input("请输入该层排序关键词（多个用空格分隔，直接回车使用自然排序）：").strip()
        if keywords_input:
            current_keywords = keywords_input.split()
            if current_keywords:
                print(f"该层将使用关键词：{current_keywords}")
    else:
        current_keywords = global_keywords

    sort_entries(dirs_to_rename, current_keywords)
    sort_entries(files_to_rename, current_keywords)

    # 处理已编号的文件夹（只递归，不重命名）
    for dirname, num in dirs_skip:
        old_path = os.path.join(root_path, dirname)
        deeper = collect_renames(
            old_path,
            num + "-", 1,
            global_keywords if not ask_per_level else None,
            ask_per_level,
            include_files=True,
            complex_mode=False
        )
        renames.extend(deeper)

    # 处理未编号文件夹（重命名 + 递归）
    for idx, dirname in enumerate(dirs_to_rename):
        old_path = os.path.join(root_path, dirname)
        new_number = prefix_base + str(start_num + idx)
        new_name = new_number + " " + dirname
        new_path = os.path.join(root_path, new_name)

        deeper = collect_renames(
            old_path,
            new_number + "-", 1,
            global_keywords if not ask_per_level else None,
            ask_per_level,
            include_files=True,
            complex_mode=False
        )
        renames.extend(deeper)
        renames.append((old_path, new_path))

    # 处理未编号文件
    for idx, filename in enumerate(files_to_rename):
        old_path = os.path.join(root_path, filename)
        new_number = prefix_base + str(start_num + idx)
        new_name = new_number + " " + filename
        new_path = os.path.join(root_path, new_name)
        renames.append((old_path, new_path))

    return renames


def check_and_fix_conflict(new_path):
    """检查并解决冲突，返回可用路径"""
    if not os.path.exists(new_path):
        return new_path
    base, ext = os.path.splitext(new_path)
    counter = 1
    while True:
        candidate = f"{base}_副本{counter}{ext}" if counter > 1 else f"{base}_副本{ext}"
        if not os.path.exists(candidate):
            return candidate
        counter += 1


def execute_renames(renames, dry_run=False):
    success = 0
    fail = 0
    for old, new in renames:
        if old == new:
            print(f"跳过：{old} -> 名称未变化")
            continue
        final_new = check_and_fix_conflict(new)
        if final_new != new:
            print(f"冲突：{new} 已存在，将使用 {final_new}")
        if dry_run:
            print(f"[预览] {old} -> {final_new}")
            success += 1
            continue
        try:
            os.rename(old, final_new)
            print(f"成功：{old} -> {final_new}")
            success += 1
        except Exception as e:
            print(f"错误：{old} -> {final_new} 失败：{e}")
            fail += 1
    return success, fail


def parse_start_number(user_input):
    parts = user_input.split('-')
    if not parts or not parts[-1].isdigit():
        raise ValueError("起始编号的最后一个部分必须是数字，例如 1-1 或 1-2-3")
    start_num = int(parts[-1])
    prefix_base = '-'.join(parts[:-1])
    if prefix_base:
        prefix_base += '-'
    else:
        prefix_base = ''
    return prefix_base, start_num


def main():
    # 获取根目录
    if len(sys.argv) > 1:
        root = sys.argv[1]
    else:
        root = input("请输入根目录路径（绝对或相对）：").strip()
    if not root:
        print("路径为空，退出。")
        sys.exit(0)
    if not os.path.isdir(root):
        print(f"错误：路径 '{root}' 不存在或不是目录。")
        sys.exit(1)
    root = os.path.abspath(root)
    print(f"根目录：{root}")

    # 选择模式
    mode_choice = input("\n请选择操作模式：\n1 - 简易模式（快速重命名，无详细预览）\n2 - 复杂模式（逐层详细列出、预览并确认）\n请输入数字（1或2）：").strip()
    while mode_choice not in ('1', '2'):
        mode_choice = input("输入无效，请输入1或2：").strip()
    complex_mode = (mode_choice == '2')

    if not complex_mode:
        # 简易模式：询问全局关键词或逐层
        mode = input("请选择排序模式：\n1 - 全局统一关键词\n2 - 逐层自定义关键词（快速）\n请输入数字（1 或 2）：").strip()
        while mode not in ('1', '2'):
            mode = input("输入无效，请输入 1 或 2：").strip()
        ask_per_level = (mode == '2')
        global_keywords = None
        if not ask_per_level:
            keywords_input = input("请输入全局排序关键词，多个用空格分隔（直接回车使用自然排序）：").strip()
            if keywords_input:
                global_keywords = keywords_input.split()
                if global_keywords:
                    print(f"全局关键词：{global_keywords}")
    else:
        # 复杂模式：强制逐层详细，不询问全局
        ask_per_level = True
        global_keywords = None

    # 获取起始编号
    while True:
        user_input = input("请输入起始编号（例如 1-1 或 1-2-3）：").strip()
        if not user_input:
            print("起始编号不能为空，请重新输入。")
            continue
        try:
            prefix_base, start_num = parse_start_number(user_input)
            break
        except ValueError as e:
            print(f"输入错误：{e}，请重新输入。")
    print(f"起始编号解析：前缀 '{prefix_base}'，起始数字 {start_num}")

    # 收集重命名计划（根目录不处理文件）
    print("\n开始扫描...")
    renames = collect_renames(root, prefix_base, start_num,
                              global_keywords, ask_per_level,
                              include_files=False,
                              complex_mode=complex_mode)

    if not renames:
        print("没有需要重命名的条目（所有内容可能已编号）。")
        return

    print(f"\n共找到 {len(renames)} 个条目需要重命名。")
    print("\n重命名计划预览（前10项）：")
    for i, (old, new) in enumerate(renames[:10]):
        print(f"  {old} -> {new}")
    if len(renames) > 10:
        print(f"  ... 还有 {len(renames)-10} 项")

    # 最终确认（回车即执行）
    answer = input("\n是否继续执行重命名？(回车=执行, n=取消): ").strip().lower()
    if answer == 'n':
        print("已取消操作。")
        return

    print("\n开始重命名...")
    success, fail = execute_renames(renames, dry_run=False)
    print(f"\n完成：成功 {success} 项，失败 {fail} 项。")
    if fail > 0:
        print("请检查错误信息。")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n用户中断，退出。")
        sys.exit(0)
    except Exception as e:
        print(f"未预期的错误：{e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)