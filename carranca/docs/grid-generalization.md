# Grid generalization — one JS for all the ag-grid pages

**Status 2026-12-01: version 0.4, all 7 grid pages converted and checked in the browser**: `sep_validate`, `sep_log_grid`
(2026-11-30), `spd_grid`, `scm_grid`, `sep_grid`, `received_files_mgmt`, `sep_mgmt` (2026-12-01). The page data comes in
`Canoa.grid`, written by the layout. Since 0.4: the row is restored **by code** (`activeCode`, see "Row restored by code"
below) and scrolled to the middle of the view, a `bool` kind (centered, fixed to its header), ag-grid is pinned (36.3.0)
and the selection uses the object syntax (#91). The export page (`scm_export_ui_display`) is not a grid page: only its selection syntax was updated.
Files: `static/js/canoa_ag_grid.js`, `tools/canoa_ag_grid_test.js` (20 tests, `node carranca/tools/canoa_ag_grid_test.js`), this doc.
Version 0.1 (2026-11-10) also carried a layout language inside `colMetaInfo`, `order`, `hiddenFields`, `align` and
`restoreCode`; dropped on 2026-11-12: no page needs them, and the code read "compiled". Add back one when a page asks for it.

## Why

Eight pages build the same ag-grid by hand. The same lines are copied in each `*_grid.js`:
`rowSelection`, `onGridReady` (select the row of `cargo`), `onCellFocused` → `setActiveRow`, `agGrid.createGrid(...)`.
The same decisions are made again per grid: date and number formats, column widths, header decoding, alignment.
Each fix (right-aligned numbers, `decodeHtmlEntities`, header centering) had to be done grid by grid.

## What is common and what is an exception

| Grid | Common part | Exception (stays in the page) |
|---|---|---|
| `sep_log_grid.js` | all | none (read only, no `cargo`) |
| `spd_grid.js` | all | none |
| `scm_grid.js` | all | `color` cell: a color chip (`boxShadow`) |
| `sep_grid.js` | all | `setActiveRow` also sets the icon and the [Baixar] button |
| `received_files_mgmt.js` | all | the `FileAvailableFilter`, cell class of a missing file |
| `sep_validate.js` | all | `onSelectionChanged` (the [Revalidar] rule), `grid-item-attention` cell class |
| `sep_mgmt.js` | selection, `cargo`, widths | editable select column, `valueSetter`, `doGridCargo` |
| `scm_export_ui_display.js` | grid options | the drag and drop of the reticule (unrelated to ag-grid) |

## The module: `CanoaAgGrid` (static/js/canoa_ag_grid.js)

A classic script (no `import`, like the other grid files). No globals: the page passes its data,
`CanoaAgGrid.create(Canoa.grid, options)`. `Canoa.grid` = `{id, colMeta, rows, locale}` (`colMeta`: `[{n, h}]`),
plus `cargo`, `cargoKeys`, `colCode` for the grids that post the active row.

```js
const { api } = CanoaAgGrid.create(Canoa.grid, {
    columns: { name: { flex: 3 }, qty: { kind: 'int' }, done_at: { kind: 'iso-datetime', width: '16rem' } },
    restoreRow: true,        // on ready, select the row Canoa.grid.activeCode, else cargo[cargoKeys.row_index], else the first
    keepSelected: true,      // a row stays selected (no deselect by click)
    onActiveRow: (row, ix) => { ... },  // the page's own reaction to a new active row
    onReady: params => { ... },         // after the row was restored
    gridOptions: { onSelectionChanged }, // raw ag-grid options, merged last
});
```

**Columns** come from `Canoa.grid.colMeta` (the DB text `colMetaInfo`, in its order). Per column, in `columns`, by field name:

| Option | Effect |
|---|---|
| `kind` | `text` (default), `int`, `decimal` (always one decimal, pt-BR `2,4`), `percent`, `date`, `datetime`, `iso-date`, `iso-datetime`, `right`, `center`; the date-times show `hh:mm`, no seconds (`datetime` pt-BR: `18/08/2026 11:34`, no comma) |
| `flex: n` | flex size (default 1) |
| `minWidth` | of a flex column: px or `'12rem'` (default `'8rem'`); in a narrow window the grid scrolls instead of squeezing it |
| `width` | px, `'12rem'` or `'header'` (as wide as the header text); `wrap: true` also wraps the header |
| `hide: true` | hidden column (a column with an empty header in `colMetaInfo` is hidden anyway) |
| `colDef` | ag-grid column definition merged **last**: it can override anything (the escape hatch) |

Rules built in:
- Headers go through `decodeHtmlEntities` (the DOM is used only if the text has an `&` and a `;`).
- A `colMeta` column that the rows do not have is left out (eg `user_curr` of `sep_grid`, not sent to non-power users).
- A name in `columns` that is not in `colMeta` is reported in the console (a typo is noticed).
- A date kind (`date`, `datetime`, `iso-date`, `iso-datetime`) without `width` or `flex` is fixed to its text:
  the length of a sample date formatted by the kind itself (eg 16 chars for `iso-datetime`), so no page sets it.
- A flex column never shrinks below its `minWidth`: only the flex columns give way in a narrow window
  (the fixed ones keep their width), without a floor they were squeezed to nothing.
- Never calls `sizeColumnsToFit()`: only `flex` or `width`, never both mixed (ag-grid docs say they fight).
- The row selection syntax lives in one function, `selectionOptions()`: issue #91 becomes a one-place change.

## Each grid, with the module

`sep_log_grid.js` (converted 2026-11-30, 38 lines → 4):
```js
CanoaAgGrid.create(Canoa.grid, { keepSelected: true, columns: { done_at: { kind: 'datetime' } } });
```

`spd_grid.js`:
```js
CanoaAgGrid.create(Canoa.grid, {
    restoreRow: true,
    columns: {
        id: { hide: true }, spd_name: { flex: 4 }, layer_name: { flex: 2 }, layer_crs: { flex: 2 },
        layer_health: { kind: 'percent', flex: 2 }, features_count: { kind: 'int', flex: 2 }, attributes: { flex: 3 },
    },
});
```

`sep_validate.js` (the common part; `onSelectionChanged` and the cell classes stay):
```js
CanoaAgGrid.create(Canoa.grid, {
    columns: {
        sep_fullname: { flex: 2 }, manager_name: { flex: 1 },
        uploaded_at: { kind: 'iso-date', wrap: true },
        validated_at: { kind: 'iso-datetime', wrap: true, colDef: { cellClassRules: { 'grid-item-changed': isChangedToday } } },
        validator_version: { width: '10rem', wrap: true, colDef: { cellClassRules: { 'grid-item-attention': isOtherValidatorVersion } } },
        report_errors: { kind: 'int', width: 'header' }, report_warns: { kind: 'int', width: 'header' },
    },
    gridOptions: { onSelectionChanged },
});
```

`sep_grid.js` (the icon and the button are the exception, in `onActiveRow`):
```js
CanoaAgGrid.create(Canoa.grid, {
    restoreRow: true,
    columns: { id: { hide: true }, icon_file_name: { hide: true }, scm_name: { flex: 3 }, name: { flex: 3 },
               user_curr: { flex: 3 }, spd_name: { flex: 3 }, visible: { kind: 'center', flex: 1 } },
    onActiveRow: row => { icon.src = row.data[colIconUrl]; btnDownload.disabled = !row.data.spd_name; },
});
```

`scm_grid.js`: same, plus `color: { colDef: { cellStyle: p => ({ boxShadow: `inset 4em 0 0 ${p.value}`, paddingLeft: '4.3em' }) } }`.

`received_files_mgmt.js`, `scm_export_ui_display.js` and `sep_mgmt.js` follow the same pattern; their exceptions are the ones in the table above.

## What it takes to adopt it (not done)

1. `canoa.css`: add the header centering class (the Bootstrap `text-center` and ag-grid's `ag-center-aligned-header` never worked):
   ```css
   .grd-header-center .ag-header-cell-label { justify-content: center; }
   ```
2. In each page template, `<script src="...canoa_ag_grid.js">` before the page script. The page script shrinks to the `create({...})` call.
3. Adopt one grid at a time, simplest first: `sep_log_grid`, `spd_grid`, `scm_grid`, `sep_grid`, `received_files_mgmt`, `sep_validate`; `sep_mgmt` last.
   Each one is tested in the browser against the old behavior (widths, alignment, row restored after returning from an edit).
4. When a page is converted, delete its old copy of the common code; `ag-grid-helper.js` (an unused ES module with the old `columnApi`) can go.

## Things this settles from the "ag-grid revision" list

Header centering (class above), `flex` vs `sizeColumnsToFit` (never mixed), right-aligned numbers (`kind: 'int'`),
`decodeHtmlEntities` shared (with Miguel's `&` and `;` shortcut), the selection syntax in one place (#91).

## Decided 2026-11-16: the page data goes in `Canoa.grid`

Loose globals today: each grid template writes `colMeta`, `gridRows`, `gridID` and `userLocale` in an inline `<script>`
(the edit grids also `cargo`, `cargoKeys`, `colCode`); the same lines are in eight templates. The values come from Jinja,
so the inline script stays, but as one object on the namespace that already exists, `window.Canoa` (`canoa.js`):

```js
Canoa.grid = {
    id: '{{ grid_id | default("ag-grid-id") }}',
    colMeta: {{ grid_col_meta | default([]) | tojson | safe }},
    rows: {{ grid_data | default([]) | tojson | safe }},
    locale: '{{ userLocale }}',
};
```

- **One reader.** Only `CanoaAgGrid.create()` reads them: the `typeof cargo !== 'undefined'` checks and the matching
  `var` lines of `ts-check.js` go away.
- **Order.** `sep_validate` was converted straight to the final shape (2026-11-16, checked in the browser 2026-11-30);
  the other pages follow, one at a time.
- **Layout, opt-in.** `layouts/grid.html.j2` writes `Canoa.grid` and loads `canoa_ag_grid.js` only when the page's Python
  passes `grid_rows` (instead of `grid_data`); the pages not converted are untouched. `cargo`, `cargoKeys` and `colCode`
  are not written yet: they are added to the layout with the first edit grid that is converted.
- `validatorReady` was removed: `is_other_validator_version` (from `sep_validate.py`) already marks no row when the
  current validator version is unknown.

## Decided 2026-11-30: the column's behavior lives in the page's JS

`kind`, width and `colDef` are set in the page's `columns` option, not in the DB text `colMetaInfo`. They are tied to
code (the formatter, the cell classes, what Python sends, eg ISO dates from `to_iso_dt`); the DB holds what users read:
the column list, order and headers. Sorting uses the raw value, so a date column sorts right whatever its display.

## Open questions

- **`colMeta` order.** The columns follow the order of the DB text `colMetaInfo`. Today each grid fixes its own order in code.
  If the DB order is not the one wanted, fix the DB text (an `order` option existed in 0.1; add it back if a text can't change).
- **Hidden columns.** A column hides when its header is empty or with `hide: true`. Check each `colMetaInfo` for the id/icon columns:
  a non-empty header there needs `hide: true`.
- **ag-grid version.** Pinned 2026-12-01 to 36.3.0 (`includes/grid-header.html.j2`), the version the grids were checked with.
  `selectionOptions()` uses the object syntax (`mode: 'singleRow'`, `enableClickSelection`), #91. Before raising the
  pinned version, check the selection and the column options against its release notes.
- **`sep_validate` restore.** It posts to itself (not through `grid_route`), so it still starts on the first row. The server
  would find the row by `sep_id` (the `id` changes after a successful revalidation) and pass `grid_active_code`.

## Row restored by code (0.4, 2026-12-01)

An editor or a page that returns to a grid sends `<grid>/!@@_<code>` (`UiActResponseProxy().show_on(code)`), in the URL or
inside the JSON cargo (`sep_log_grid`'s [Voltar]). `UiActResponse` reads it back as `code = show` + `active_code`;
`grid_route` calls `show_grid(active_code)`; the grid's `get_*_grid(active_code)` passes `grid_active_code`; the layout
writes `Canoa.grid.activeCode`; `restoreRow` looks the row up by `colCode` (`startRow`), scrolls to it and selects it.
Not found (eg the row is gone) → the `cargo` index → the first row. An insert returns without a code (first row).
Wired: `spd_new_edit`, `scm_new_edit`, `sep_new_edit` and `sep_log_grid` → `sep_grid`.
- **Column widths.** Set in the page's `columns` option, nothing comes from the DB. Since 2026-11-30 the date kinds
  size themselves (rule above). Cell content is not measured: free text uses `flex` + `minWidth`; ag-grid's
  `autoSizeStrategy` stays an idea (check it against the version that is loaded).
- **Python side.** Not touched: `js_ui_dictionary` already gives every grid its `colMeta`. A shared Python helper for the
  row preparation (`to_code`, ISO dates) is a possible next step, after the JS.
