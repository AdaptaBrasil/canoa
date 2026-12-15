"""
main_menu_helper.py
The navbar's menus: the structure with text placeholders is code (templates/includes/main_menu.json.j2), the TEXTS are strings of the DB (ui_items, section
appMenu, one row each), as every UI text of Canoa.

Used by:
    tools/main_menu_writer.py   main_menu.json.j2 -> templates/includes/main_menu.html.j2 (make_main_menu):
                                   the routes, conditions and `active` as Jinja, each text as a lookup mm['name']
    the app                        the Jinja global main_menu_texts (carranca/__init__.py): menu_texts() turns the strings
                                   of appMenu (get_section, cached) into that lookup

A text in main_menu.json.j2:
    "{{name}}"     the string `name` of appMenu (an item's tooltip is `<key>Title`); in the DB a string may hold
                   Jinja placeholders (eg Sobre {{ app_name }}), the app renders them
    any other      written as it is, eg "{{ j_user.name }}" (Jinja of the template)

A menu (see main_menu.json.j2):
    key, id        the menu's name and its toggle's html id
    text           the toggle's text
    show           all | power | user (= not power)
    if             optional, j_user's attributes that must match, eg {"temp": false}
    items_if       optional, the template variable that gates the menu's items (eg nav_sub_menu)
    toggle_class   optional, extra class of the toggle (eg {{sep_menu_class}})
    active_also    optional, routes of pages that belong to the menu without an item (eg the SEP log)
An item:
    key            the item's name
    route          {"private": "sep_edit", "code": "ui_act_add"} | {"public": "docs", "publicDocName": "aboutApp"}
                   | {"url": "https://...", "target": "_blank", "rel": "noopener noreferrer"};
                   the other keys are the route's parameters; "ui_act_add" / "ui_act_shw" are Jinja globals
    text, title    see "A text" above
    show           all | power | user (= not power)
    if             optional, j_user's attributes that must match, eg {"email_verified": false}
    divider_before, disabled, shift_click (the route of a Shift+click, eg "Sair" clears the UI cache)

Active (Bootstrap's `active`, where the user is): an item is active when the page's endpoint is its route's and every
literal parameter matches (`publicDocName`, `code=ui_act_add`: [Inserção] only when adding); `ui_act_shw` is not
compared (a grid also gets `!@@_<code>` and cargo codes). A menu's toggle is active when the page is one of its items'
endpoints or of its `active_also`.

No app import: the tool runs it without the app.

Equipe da Canoa -- 2026 + Anthropic Claude
mgd 2026-12-01
"""

# cSpell:ignore noopener noreferrer endfor

import re
from typing import Any, Callable, Dict, List

MENU_SECTION = "appMenu"  # ui_sections of the menu's strings (get_app_menu)

# route parameter values that are Jinja globals (written bare, not quoted)
_JINJA_GLOBALS = ("ui_act_add", "ui_act_shw")
# route keys that are not parameters of the route
_ROUTE_KEYS = ("private", "public", "url", "target", "rel")
# "{{name}}": a string of appMenu
_STRING_REF = re.compile(r"\{\{\s*(\w+)\s*\}\}")
_INDENT = "    "


def _text(value: str) -> str:
    """A main_menu.json.j2 text as Jinja: "{{name}}" -> {{ mm['name'] }} (the string of appMenu), anything else as it is."""
    match = _STRING_REF.fullmatch(value.strip())
    return f"{{{{ mm['{match.group(1)}'] }}}}" if match else value


def _show_condition(show: str) -> str:
    # the Jinja condition of `show`, "" for all
    return {"power": "j_user.power", "user": "not j_user.power"}.get(show, "")


def _item_condition(item: Dict[str, Any]) -> str:
    # `show` and `if` joined, "" when the item is always shown
    conditions = [_show_condition(item.get("show", "all"))]
    conditions += [f"{'' if value else 'not '}j_user.{name}" for name, value in item.get("if", {}).items()]
    return " and ".join(c for c in conditions if c)


def _param(value: Any) -> str:
    if value in _JINJA_GLOBALS or not isinstance(value, str):
        return str(value)
    return f"'{value}'"


def _href(route: Dict[str, Any]) -> str:
    """The href, as Jinja: {{ private_route('sep_edit', code=ui_act_add) }}, or the url as it is."""
    params = [f"{key}={_param(value)}" for key, value in route.items() if key not in _ROUTE_KEYS]
    for kind in ("private", "public"):
        if kind in route:
            args = ", ".join([f"'{route[kind]}'"] + params)
            return f"{{{{ {kind}_route({args}) }}}}"
    return route.get("url", "#")


def _endpoint(route: Dict[str, Any]) -> str:
    # the Flask endpoint of a route (bp_private.sep_grid), "" for a url
    for kind in ("private", "public"):
        if kind in route:
            return f"bp_{kind}.{route[kind]}"
    return ""


def _active_condition(route: Dict[str, Any]) -> str:
    """Jinja: the page is this route (its endpoint and literal parameters), "" for a url."""
    endpoint = _endpoint(route)
    if not endpoint:
        return ""
    conditions = [f"page_endpoint == '{endpoint}'"]
    for key, value in route.items():
        if key in _ROUTE_KEYS or value == "ui_act_shw" or not isinstance(value, str):
            continue
        conditions.append(f"page_args.get('{key}') == {_param(value)}")
    return " and ".join(conditions)


def _item_html(item: Dict[str, Any]) -> List[str]:
    """One item -> its line(s): an optional divider, the item's `active` test, then <li><a ...>text</a></li>."""
    route = item.get("route", {})
    lines = ['<li><hr class="dropdown-divider"></li>'] if item.get("divider_before") else []
    active = ""
    if not item.get("disabled") and (condition := _active_condition(route)):
        lines.append(f"{{% set item_active = {condition} %}}")
        active = "{{ ' active' if item_active }}"

    attrs = [f'href="{_href(route)}"', f'title="{_text(item.get("title", ""))}"']
    if "target" in route:
        attrs.append(f'target="{route["target"]}"')
    if "rel" in route:
        attrs.append(f'rel="{route["rel"]}"')
    if shift := item.get("shift_click"):
        attrs.append(f"onclick=\"if(event.shiftKey){{event.preventDefault();window.location.href='{_href(shift)}';}}\"")

    css = "dropdown-item disabled" if item.get("disabled") else f"dropdown-item{active}"
    # aria-current with its own leading space: nothing at all is left behind when the item is not active
    aria = "{{ ' aria-current=\"page\"' if item_active }}" if active else ""
    lines.append(f'<li><a class="{css}" {" ".join(attrs)}{aria}>{_text(item.get("text", ""))}</a></li>')
    return lines


def _wrap(lines: List[str], condition: str, indent: str) -> List[str]:
    # lines inside {% if condition %} ... {% endif %}, or as they are when there is no condition
    body = [f"{indent}{line}" for line in lines]
    if not condition:
        return body
    return [f"{indent}{{% if {condition} %}}"] + [f"{_INDENT}{line}" for line in body] + [f"{indent}{{% endif %}}"]


def _menu_html(menu: Dict[str, Any]) -> List[str]:
    # active toggle: the page is one of the menu's (its items' endpoints, then active_also), in their order, once each
    routes = [item.get("route", {}) for item in menu.get("items", [])] + menu.get("active_also", [])
    endpoints = list(dict.fromkeys(e for e in (_endpoint(r) for r in routes) if e))
    toggle_active = f"{{{{ ' active' if page_endpoint in {endpoints} }}}}" if endpoints else ""
    toggle_class = " ".join(
        c for c in ["nav-link dropdown-toggle unselectable-text {{nav_button_state}}", menu.get("toggle_class", "")] if c
    )
    toggle_class += toggle_active

    # the items, consecutive ones with the same condition share one {% if %};
    # an item condition that is the menu's own is already true inside the menu, it is left out
    menu_condition = _item_condition(menu)  # `show` and `if`, as an item's
    items: List[str] = []
    group: List[str] = []
    group_condition = None
    for item in menu.get("items", []):
        condition = _item_condition(item)
        condition = "" if condition == menu_condition else condition
        if group and condition != group_condition:
            items += _wrap(group, group_condition or "", _INDENT * 2)
            group = []
        group_condition = condition
        group += _item_html(item)
    if group:
        items += _wrap(group, group_condition or "", _INDENT * 2)

    ul = [f'{_INDENT}<ul class="dropdown-menu">'] + items + [f"{_INDENT}</ul>"]
    if items_if := menu.get("items_if"):
        ul = [f"{_INDENT}{{% if {items_if} %}}"] + ul + [f"{_INDENT}{{% endif %}}"]

    toggle = f'<a class="{toggle_class}" href="#" id="{menu["id"]}" role="button" data-bs-toggle="dropdown">{_text(menu.get("text", ""))}</a>'
    lines = [f"{{# ── menu: {menu['key']} ── #}}", '<li class="nav-item dropdown">', f"{_INDENT}{toggle}", *ul, "</li>"]
    return _wrap(lines, menu_condition, "")


def make_main_menu(menu_data: Dict[str, Any], source: str, tool: str) -> str:
    """main_menu.json.j2's structure -> the Jinja template of the menus (main_menu.html.j2)."""
    lines = [
        f"{{# GENERATED by {tool} from {source} -- do not edit: edit the JSON and run the tool.",
        "   Included by includes/navigator.html.j2, which sets j_user, sep_menu_class. #}",
        "",
        f"{{# the texts: strings of {MENU_SECTION} (ui_items), cached and rendered by the app (Jinja global main_menu_texts) #}}",
        "{% set mm = main_menu_texts(j_user) %}",
        "{# where the user is: the menu and the item of this page are `active` #}",
        "{% set page_endpoint = request.endpoint %}",
        "{% set page_args = request.view_args or {} %}",
        "",
    ]
    for menu in menu_data.get("menus", []):
        lines += _menu_html(menu) + [""]
    lines.append("{# eof #}")
    return "\n".join(lines) + "\n"


class MenuTexts(dict):
    """The strings of appMenu by name; a missing one shows its name ([name]) instead of nothing."""

    def __missing__(self, key: str) -> str:
        return f"[{key}]"


def menu_texts(strings: Dict[str, Any], render: Callable[[str], str]) -> MenuTexts:
    """The strings of appMenu (get_section) -> the lookup of the template (mm['sepInsert']); `render` does the
    placeholders of the strings that have them (eg Sobre {{ app_name }})."""
    return MenuTexts(
        {name: (render(text) if "{{" in text else text) for name, text in strings.items() if isinstance(text, str)}
    )


# eof
