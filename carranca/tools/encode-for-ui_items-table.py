"""
encode-for-ui_items-table.py
See table ui_items.text

This utility encodes UTF-8 text using named HTML entities for non-ASCII characters.
Specifically designed for UI items where legibility and HTML tag preservation are required.

Mapping logic:
  - ASCII (0-127): Maintained exactly as is (preserves <br>, <div>, etc.)
  - Non-ASCII (>127): Converted to Named Entities (e.g., &ccedil;, &atilde;)

Idea: mgd
Tandem work: Gemini & mgd
Date: 2026-04-10

Equipe Canoa
"""

# cSpell:words pyperclip


import html.entities
import sys

# Optional dependency for clipboard support
try:
    import pyperclip

    _CLIPBOARD_AVAILABLE = True
except ImportError:

    _CLIPBOARD_AVAILABLE = False

class _EntityMap(dict):
    """Named entity of codes > 127; a code > 127 without a name gets its numeric entity (eg U+2011 -> &#8209;)."""

    def __missing__(self, cp: int) -> str:
        if cp <= 127:
            raise LookupError(cp)  # ASCII: translate() keeps it as it is
        return f"&#{cp};"


# AUTHORITATIVE BLUEPRINT: Pre-compute named entity mapping for codes > 127
_NAMED_ENTITY_MAP = _EntityMap({cp: f"&{name};" for cp, name in html.entities.codepoint2name.items() if cp > 127})


def encode_for_ui_items_table(text: str, copy_to_clipboard: bool = True) -> str:
    """
    Converts characters with diacritics into HTML named entities.
    ASCII characters (0-127) remain untouched.
    """
    # Default fallback for testing if no text is provided
    if not text:
        text = "O token de recuperação não<br> foi reconhecido."

    # Efficient translation using C-level mapping
    result = text.translate(_NAMED_ENTITY_MAP)

    if copy_to_clipboard:
        if _CLIPBOARD_AVAILABLE:
            try:
                pyperclip.copy(result)
            except Exception as e:
                print(f"Warning: Clipboard copy failed ({e})", file=sys.stderr)
        else:
            print("Warning: 'pyperclip' not installed. Result not copied.", file=sys.stderr)

    return result


def _encode(text: str, copy_to_clipboard: bool = True) -> str:
    """Helper wrapper for the encoding task."""
    return encode_for_ui_items_table(text, copy_to_clipboard)


if __name__ == "__main__":
    # Target text for conversion:
    input_text = "{nome}, confirma o encerramento da sessão?"  # Leave empty to use the default sample

    encoded_text = _encode(input_text)

    line_width = max(len(encoded_text), 40)
    print("-" * line_width)
    print(input_text)
    print(encoded_text)
    print("-" * line_width)

    if _CLIPBOARD_AVAILABLE and encoded_text:
        print("Result encoded and copied to clipboard.")

# eof
