"""

ui-action-response <-> py communication infrastructure

mgd

"""

# cSpell:words nsert

import json
from typing import Optional, Tuple, Any, Dict

from ..helpers.py_helper import to_int
from ..helpers.types_helper import Usual_Dict, Json_Text
from ..common.app_error_assistant import AppStumbled

DATA_SEPARATOR = "_"


class UiActResponseKeys:
    # Defines the response's ui commands actions keys of `sep_grid` `scm_grid`, scm_e etc
    action = "act"
    code = "code"
    row_index = "idx"
    grid = "grd"
    data = "data"
    # request actions:
    unknown = "?"
    edit = "E"
    insert = "I"
    delete = "D"
    save = "S"
    export = "X"
    download = "W"
    log = "L"


class UiActResponse:
    action: str = ""
    code: str = ""
    row_index = 0
    active_code: str = ""  # with `show`: the code of the row the grid starts on ("!@@_<code>")
    data: Dict[str, Any]

    def _get_value(self, key: str) -> str:
        value = self.data[key] if key in self.data else "?"
        return value

    def __init__(self, cmd_text_or_code: str | Json_Text):
        try:
            ## is 'cmd_text_or_code' is json?
            self.data = json.loads(cmd_text_or_code)
            self.action = self._get_value(UiActResponseKeys.action)[0]
            self.code = self._get_value(UiActResponseKeys.code)
            self.row_index = to_int(self._get_value(UiActResponseKeys.row_index))
        except:
            ## No, 'cmd_text_or_code' is not json, so is s code
            code = cmd_text_or_code.strip()
            if code in [
                UiActResponseProxy.add,
                UiActResponseProxy.null,
                UiActResponseProxy.show,
            ] or code.startswith(UiActResponseProxy.show_on_row):
                # TODO: code => cmd
                self.code = code
            else:
                raise AppStumbled(f"Unknown UI Action Response <code>{code}</code>.")

        # "!@@_<code>", in the url or in the cargo: `show` the grid starting on the row <code>
        # (eg back from [Editar] or [Ver log]), see UiActResponseProxy.show_on
        if str(self.code).startswith(UiActResponseProxy.show_on_row):
            self.active_code = self.code[len(UiActResponseProxy.show_on_row) :]
            self.code = UiActResponseProxy.show

    def initial(self) -> Usual_Dict:
        return {
            "action": "",
            "row_index": self.row_index,
            "code": "",
            "data": None,
        }

    def encode(self) -> str:
        data = UiActResponseProxy().encode(self.action, self.code, self.row_index)
        return data


class UiActResponseProxy:
    # Send response from UI
    add = "!--"  # confuse the enemy
    null = "!~~"  # wavy / null-ish
    show = "!@@"  # 👀 big crazy eyes
    show_on_row = show + DATA_SEPARATOR  # "!@@_<code>", see show_on

    def has_data(self, data: str) -> bool:
        # action:code
        return DATA_SEPARATOR in data

    def encode(self, action: str, code: str, row_index=0) -> str:
        data = f"{action}{DATA_SEPARATOR}{code}{DATA_SEPARATOR}{row_index}"
        return data

    def show_on(self, active_code: str) -> str:
        # `show` the grid starting on the row `active_code` (UiActResponse reads it back as .active_code)
        return f"{self.show_on_row}{active_code}" if active_code else self.show

    def decode(self, data: str) -> Tuple[Optional[str], str, Optional[int]]:
        if not self.has_data(data):
            code = data
            return None, code, None

        """
        action:code:row_index
        -----------
        `action` can be:
            » None: is a call from the menu, no action.
              After edit or insert, return to standard login()
                or
            » [C]reate, [I]nsert, [E]dit
            It is the first char of the button that trigger the action in
                `private/sep_grid.html.j2`
            and routed here via
                `private/rout("/sep_grid/<code>")`
            See sep_grid.html.j2  { -- Action Triggers -- }
            After edit or insert, return to the calling grid & select this row
        """
        action = data.split(DATA_SEPARATOR)[0]

        """
        `code` can be:
            » GridAction.add : insert a new SEP
              or
            » The obfuscate ID of the SEP to edit
              or
            ...
        """
        code = data.split(DATA_SEPARATOR)[1]

        """
        `row_index` is the selected row index of a grid, selected again on return
        # TODO, now optional
        """
        row_index = to_int(f"{data}{DATA_SEPARATOR}".split(DATA_SEPARATOR)[2], 0)

        return action, code, row_index


# eof
