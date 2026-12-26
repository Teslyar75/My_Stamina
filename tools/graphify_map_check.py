#!/usr/bin/env python3
import argparse
import os
import re
import sys

def collect_python_files(root_dir):
    py_files = []
    for dirpath, dirnames, filenames in os.walk(root_dir):
        rel_dir = os.path.relpath(dirpath, root_dir)
        parts = rel_dir.split(os.sep)
        if 'stamina' in parts and len(parts) == 1:
            for filename in filenames:
                if filename.endswith('.py'):
                    full_path = os.path.join(dirpath, filename)
                    rel_path = os.path.relpath(full_path, root_dir).replace('\\', '/')
                    py_files.append(rel_path)
    return py_files

def collect_documented_files(sections_dir):
    documented = set()
    if os.path.exists(sections_dir):
        for filename in os.listdir(sections_dir):
            if filename.endswith('.md'):
                filepath = os.path.join(sections_dir, filename)
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                patterns = [
                    r'`([^`]*\.py)`',
                ]
                for pattern in patterns:
                    matches = re.findall(pattern, content)
                    for m in matches:
                        clean = m.replace('`', '').replace('stamina/', '')
                        if clean.endswith('.py'):
                            documented.add(f"stamina/{clean}")
    return documented

def estimate_module_role(filepath):
    basename = os.path.basename(filepath)
    if 'bridge' in filepath.lower():
        return "Мостик между пилотом и агентами"
    elif 'zen' in filepath.lower() and 'engine' not in filepath.lower():
        return "Зенид-режим набора"
    elif 'cockpit' in filepath.lower():
        return "Главное окно приложения"
    elif 'theme' in filepath.lower() or 'alt_ui' in filepath.lower():
        return "Тема/стили/альтернативный UI"
    elif 'screen' in filepath.lower() and 'app' not in filepath.lower() and 'orion_screen' not in filepath.lower():
        return "Экраны приложения"
    elif 'store' in filepath.lower() and 'guide' not in filepath.lower():
        return "Хранилище настроек"
    elif 'monitors' in filepath.lower():
        return "Мониторы и геометрия"
    elif 'nav' in filepath.lower() or 'back' in filepath.lower():
        return "Навигация/стек"
    elif 'hud' in filepath.lower():
        return "Виджеты интерфейса"
    elif 'guide' in filepath.lower() and 'settings' not in filepath.lower():
        return "Пошаговые подсказки"
    elif 'prompt' in filepath.lower():
        return "Коробка вопросов"
    elif 'page_help' in filepath.lower():
        return "Справка"
    else:
        return f"Модуль {basename}"

def main(argv=None):
    parser = argparse.ArgumentParser(description="Check graphify coverage for desktop Python modules")
    parser.add_argument(
        "--root",
        default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        help="Desktop repository root (defaults to the repository containing this script)",
    )
    args = parser.parse_args(argv)
    graphify_dir = os.path.abspath(args.root)
    if not os.path.isdir(os.path.join(graphify_dir, "stamina")):
        parser.error(f"not a desktop repository root (missing stamina/): {graphify_dir}")
    sections_dir = os.path.join(graphify_dir, "docs", "graphify", "sections")
    if not os.path.isdir(sections_dir):
        parser.error(f"missing graphify sections directory: {sections_dir}")

    all_py = collect_python_files(graphify_dir)
    if not all_py:
        parser.error(f"no root-level Python modules found under stamina/: {graphify_dir}")
    documented = collect_documented_files(sections_dir)
    undocumented = []
    for py in all_py:
        if py not in documented:
            module_role = estimate_module_role(py)
            undocumented.append((py, module_role))
    
    if undocumented:
        print("НЕПОКРЫТЫЕ ФАЙЛЫ:")
        print("=" * 80)
        for filepath, role in sorted(undocumented):
            print(f"{filepath} — {role}")
        print(f"\nВсего: {len(undocumented)} файлов непокрытых")
        return 1
    else:
        print("Все файлы stamina/*.py покрыты страницами карты")
        return 0

if __name__ == "__main__":
    sys.exit(main())