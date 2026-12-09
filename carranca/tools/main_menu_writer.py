"""
main_menu_writer.py
Writes templates/includes/main_menu.html.j2 (the navbar's menus) from templates/includes/main_menu.json.j2 (their structure, with text placeholders).
The texts are not in the JSON: they are strings of the DB (ui_items, section appMenu), edited as any UI text.

Run it after editing main_menu.json.j2, check the result in the browser and commit both files:
    python carranca/tools/main_menu_writer.py
A new item needs its strings too (<key> and <key>Title in appMenu), added by update_canoa.sql.
See helpers/main_menu_helper.py. The helper is loaded from its file: `import carranca...` would start the app.

Equipe da Canoa -- 2026 + Anthropic Claude
mgd 2026-12-01
"""

import sys
import json
from pathlib import Path
import importlib.util

CARRANCA = Path(__file__).resolve().parent.parent
SOURCE = CARRANCA / "templates" / "includes" / "main_menu.json.j2"
TARGET = CARRANCA / "templates" / "includes" / "main_menu.html.j2"
HELPER = CARRANCA / "helpers" / "main_menu_helper.py"


def main() -> int:
    spec = importlib.util.spec_from_file_location("main_menu_helper", HELPER)
    if spec is None or spec.loader is None:
        print(f"Cannot load [{HELPER}].")
        return 1
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)

    menu_data = json.loads(SOURCE.read_text(encoding="utf-8"))
    text = helper.make_main_menu(menu_data, source="carranca/templates/includes/main_menu.json.j2", tool="carranca/tools/main_menu_writer.py")
    # CRLF, as the working tree (git stores LF)
    TARGET.write_bytes(text.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8"))
    count = sum(len(menu.get("items", [])) for menu in menu_data.get("menus", []))
    print(f"[{TARGET.relative_to(CARRANCA.parent)}] written: {len(menu_data.get('menus', []))} menus, {count} items.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# eof
