/**
 * @preserve
 * canoa_ag_grid.js
 * version 0.5
 * 2026.11.10 -- 2026.12.03
 * Miguel Gastelumendi -- mgd + Anthropic Claude
 *
 * The common part of the ag-grid pages (sep_grid.js, scm_grid.js, spd_grid.js, sep_log_grid.js, sep_validate.js,
 * received_files_mgmt.js): the columns from colMeta, the formats by kind, the row selection and the active row
 * kept in `cargo`. What is specific of a grid is passed as options, see carranca/docs/grid-generalization.md.
 *
 * No globals: the data of the grid is the first argument, what the server sent
 *     { id, colMeta [{n, h}], rows, locale }; optional: cargo, cargoKeys, colCode (the active row is kept in `cargo`).
 *
 * Use:
 *     const { api } = CanoaAgGrid.create(Canoa.grid, {
 *         restoreRow: true,
 *         columns: { name: { flex: 3 }, qty: { kind: 'int' }, done_at: { kind: 'iso-datetime', width: '16rem' } },
 *     });
*/
// @ts-check
/* cSpell:locale en pt-br
 * cSpell:ignore numericColumn
 */
/// <reference path="./ts-check.js" />

const CanoaAgGrid = (() => {
    'use strict';

    //-------------
    // == Headers
    // ui_items.text is HTML-named-entity-encoded (see tools/encode-for-ui_items-table.py); ag-grid's headerName
    // renders as plain text, not innerHTML, so entities must be decoded (eg "Opera&ccedil;&atilde;o").
    // The DOM is used only if the text may have an entity (an `&` and a `;`).
    /**
     * @param {string} text
     * @param {any} [doc] the document; `null` where there is none (node tests)
     * @returns {string}
     */
    function decodeHtmlEntities(text, doc = typeof document === 'undefined' ? null : document) {
        if (!text || !doc) { return text; }
        if (!(text.includes('&') && text.includes(';'))) { return text; }
        const el = doc.createElement('textarea');
        el.innerHTML = text;
        return el.value;
    }

    //-------------
    // == Formats
    /** @param {number} n */
    function pad2(n) { return String(n).padStart(2, '0'); }

    /** @param {any} value a Date, or what `new Date()` accepts */
    function toDate(value) { return value instanceof Date ? value : new Date(value); }

    // ISO-style yyyy-mm-dd, not locale-dependent: local getters (not toISOString/getUTC*), so a date near
    // midnight doesn't shift to the adjacent day under a non-UTC timezone.
    /** @param {any} value */
    function isoDate(value) {
        if (!value) { return ''; }
        const d = toDate(value);
        return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
    }

    // same ISO style, plus hh:mm
    /** @param {any} value */
    function isoDateTime(value) {
        if (!value) { return ''; }
        const d = toDate(value);
        return `${isoDate(d)} ${pad2(d.getHours())}:${pad2(d.getMinutes())}`;
    }

    // The formatter of each kind of column: the cell shows the formatted value, sorting uses the raw one
    /**
     * @param {string} locale
     * @returns {Record<string, (value: any) => string>}
     */
    function formatters(locale) {
        return {
            'int': value => (value == null ? '' : Number(value).toLocaleString(locale)),
            // always one decimal, in the locale's style (pt-BR `2,4`, `120,0`)
            'decimal': value => (value == null ? '' : Number(value).toLocaleString(locale, { minimumFractionDigits: 1, maximumFractionDigits: 1 })),
            'percent': value => (value == null ? '' : `${Math.round(value)}%`),
            'date': value => (value ? toDate(value).toLocaleDateString(locale) : ''),
            // date and hh:mm (no seconds, as iso-datetime) joined by a space: toLocaleString puts a comma
            // between them (pt-BR "18/08/2026, 11:34:23")
            'datetime': value => {
                if (!value) { return ''; }
                const d = toDate(value);
                return `${d.toLocaleDateString(locale)} ${d.toLocaleTimeString(locale, { hour: '2-digit', minute: '2-digit' })}`;
            },
            'iso-date': isoDate,
            'iso-datetime': isoDateTime,
        };
    }

    //-------------
    // == Columns
    // The ag-grid definition of a kind of column:
    //     text (default) | int | decimal | percent | date | datetime | iso-date | iso-datetime | bool | right | center
    /**
     * @param {string} kind
     * @param {string} locale
     * @returns {Record<string, any>}
     */
    function kindDef(kind, locale) {
        const format = formatters(locale)[kind];
        switch (kind) {
            case 'text':
                return {};
            case 'int':
            case 'decimal':
            case 'percent':
                // numericColumn right-aligns the header and the cells
                return { type: 'numericColumn', valueFormatter: params => format(params.value) };
            case 'date':
            case 'datetime':
            case 'iso-date':
            case 'iso-datetime':
                return { valueFormatter: params => format(params.value) };
            case 'right':
                return { type: 'rightAligned' };
            case 'bool':  // centered, and narrow: see kindChars
            case 'center':
                // canoa.css: .grd-header-center .ag-header-cell-label { justify-content: center; }
                return { headerClass: 'grd-header-center', cellStyle: { display: 'flex', justifyContent: 'center' } };
            default:
                throw new Error(`CanoaAgGrid: unknown column kind [${kind}]`);
        }
    }

    // minWidth of a flex column: in a narrow window only the flex columns shrink (the fixed ones keep their width),
    // without a floor they get squeezed to nothing; with it, ag-grid shows a horizontal scrollbar instead.
    const DEFAULT_FLEX_MIN_WIDTH = '8rem';

    // Width by kind: a date kind always shows a text of the same length (10 chars `2025-12-07`, 16 chars
    // `2025-12-07 19:06`, the locale ones as the locale writes them), so its column is fixed to that text.
    // The length comes from formatting a sample date with the kind's own formatter, nothing hard-coded per kind.
    const SAMPLE_DATE = new Date(2026, 11, 28, 22, 58, 58);   // two-digit day, month, hour, min, sec: the longest
    const CHAR_REM = 0.5;    // average width of a cell character (digits, '-', ':'), in rem
    const CELL_PAD_REM = 2.25;   // ag-grid's cell padding, both sides, plus a small margin
    const DATE_KINDS = ['date', 'datetime', 'iso-date', 'iso-datetime'];
    // A bool shows `true`/`false`: its header is (almost always) the widest text, the column is fixed to it
    const BOOL_TEXT = 'false';

    /**
     * @param {string} kind
     * @param {string} locale
     * @param {string} [headerName]
     * @returns {number} the length of the kind's text, 0 for a kind of variable length
     */
    function kindChars(kind, locale, headerName = '') {
        if (kind === 'bool') { return Math.max(headerName.length, BOOL_TEXT.length); }
        return DATE_KINDS.includes(kind) ? formatters(locale)[kind](SAMPLE_DATE).length : 0;
    }

    // flex n (default 1, with a minWidth, default 8rem), or a fixed width: px, '12rem' or 'header' (as wide as
    // the header text, in rem). Without flex or width, a date or bool kind is fixed to its text (`kindChars`).
    // `wrap` lets a header longer than its (narrow) column break into two lines.
    /**
     * @param {{flex?: number, width?: number | string, minWidth?: number | string, wrap?: boolean}} spec
     * @param {string} headerName
     * @param {number} remPx the root font size, in px
     * @param {number} [chars] the length of the kind's text, 0 for a kind of variable length
     * @returns {Record<string, any>}
     */
    function sizing(spec, headerName, remPx, chars = 0) {
        /** @param {number | string} size  px, '12rem' or 'header' */
        const toPx = size => {
            if (size === 'header') { return Math.round(remPx * headerName.length); }
            if (typeof size === 'string' && size.endsWith('rem')) { return Math.round(remPx * parseFloat(size)); }
            return Number(size);
        };
        /** @type {Record<string, any>} */
        const def = {};
        if (spec.width === undefined && spec.flex === undefined && chars > 0) {
            const px = Math.round(remPx * (CHAR_REM * chars + CELL_PAD_REM));
            def.width = px;
            def.maxWidth = px;
        } else if (spec.width === undefined) {
            def.flex = spec.flex ?? 1;
            def.minWidth = toPx(spec.minWidth ?? DEFAULT_FLEX_MIN_WIDTH);
        } else {
            const px = toPx(spec.width);
            def.width = px;
            def.maxWidth = px;
        }
        if (spec.wrap) {
            def.wrapHeaderText = true;
            def.autoHeaderHeight = true;
        }
        return def;
    }

    // ag-grid's columnDefs from colMeta (the DB text colMetaInfo, in its order). A column with an empty header is hidden.
    // `columns`: the page's decisions, by field name: { kind, flex, minWidth, width, wrap, hide, colDef };
    //     colDef is an ag-grid column definition merged last, it can override anything (the escape hatch).
    // `present`: the fields the rows have; a colMeta column the rows do not have is left out
    //     (eg `user_curr` of sep_grid, not sent to non-power users).
    /**
     * @param {{
     *   colMeta: {n: string, h: string}[], columns?: Record<string, any>, present?: Set<string> | null,
     *   userLocale: string, remPx: number, decode?: (text: string) => string, warn?: (msg: string) => void
     * }} p
     * @returns {Record<string, any>[]}
     */
    function buildColumnDefs(p) {
        const columns = p.columns ?? {};
        const decode = p.decode ?? decodeHtmlEntities;
        const warn = p.warn ?? console.warn;

        // a name in `columns` that is not in colMeta is a typo: say it
        const names = new Set(p.colMeta.map(c => c.n));
        for (const name of Object.keys(columns)) {
            if (!names.has(name)) { warn(`CanoaAgGrid: [${name}] is not in colMeta, ignored.`); }
        }

        const defs = [];
        for (const { n, h } of p.colMeta) {
            if (p.present && !p.present.has(n)) { continue; }
            const spec = columns[n] ?? {};
            const headerName = decode(h ?? '');
            if (!headerName || spec.hide) {
                defs.push({ field: n, headerName, hide: true, ...spec.colDef });
                continue;
            }
            const kind = spec.kind ?? 'text';
            defs.push({
                field: n,
                headerName,
                ...kindDef(kind, p.userLocale),
                ...sizing(spec, headerName, p.remPx, kindChars(kind, p.userLocale, headerName)),
                ...spec.colDef,
            });
        }
        return defs;
    }

    //-------------
    // == Selection
    // The one place of the row selection syntax (issue #91): the object form of ag-grid 32.2+, the string form
    // ('single' + suppressRowDeselection) is deprecated. Checked against the version pinned in includes/grid-header.html.j2.
    // A click selects the row (no checkbox column); with keepSelected, a Ctrl+click does not deselect it.
    /** @param {boolean} keepSelected a row stays selected (no deselect by click) */
    function selectionOptions(keepSelected) {
        return {
            rowSelection: {
                mode: 'singleRow',
                checkboxes: false,
                enableClickSelection: keepSelected ? 'enableSelection' : true,
            },
        };
    }

    //-------------
    // == Start row
    // The row the grid starts on: the one whose code is `data.activeCode` (eg back from [Editar], the server sends it),
    // by code and not by index, so a row that moved (sorted, inserted) is still found; else the row at `rowIndex`.
    /**
     * @param {any} api ag-grid's api
     * @param {{activeCode?: string, colCode?: string}} data
     * @param {number} rowIndex the fallback
     * @returns {any} the row node, null if the grid has no rows
     */
    function startRow(api, data, rowIndex) {
        let found = null;
        if (data.activeCode && data.colCode !== undefined) {
            const code = String(data.activeCode);
            api.forEachNodeAfterFilterAndSort((/** @type {any} */ node) => {
                if (!found && String(node.data?.[data.colCode]) === code) { found = node; }
            });
        }
        return found ?? api.getDisplayedRowAtIndex(rowIndex);
    }

    //-------------
    // == Create
    /**
     * @param {{
     *   id: string, colMeta: {n: string, h: string}[], rows: any[], locale: string,
     *   cargo?: Record<string, any> | null, cargoKeys?: Record<string, string>, colCode?: string, activeCode?: string
     * }} data
     *   the data of the grid, what the server sent (the layout writes it as `Canoa.grid`):
     *   id: of the grid's element;  colMeta: the columns, name and header;  rows;  locale: of the user
     *   cargo, cargoKeys, colCode: only the grids that post the active row (eg to edit it)
     *   activeCode: the code of the row to start on (restoreRow), see startRow
     * @param {{
     *   columns?: Record<string, any>, keepSelected?: boolean, restoreRow?: boolean,
     *   onActiveRow?: (row: any, rowIndex: number) => void, onReady?: (params: any) => void,
     *   gridOptions?: Record<string, any>
     * }} [options]
     *   the page's decisions:
     *   columns: the page's column decisions, see buildColumnDefs
     *   keepSelected: a row stays selected (no deselect by click)
     *   restoreRow: on ready, select (and scroll to) the row `data.activeCode`, else `cargo[cargoKeys.row_index]`, else the first
     *   onActiveRow: the page's own reaction to a new active row (an exception, eg icon, buttons)
     *   onReady: after the row was restored (eg set the focus on a cell)
     *   gridOptions: ag-grid options merged last (an exception, eg onSelectionChanged)
     */
    function create(data, options = {}) {
        if (!data) { throw new Error('CanoaAgGrid.create: the data of the grid is missing (`Canoa.grid`).'); }
        const cargo = data.cargo ?? null;
        const keys = data.cargoKeys ?? {};

        // the active row is kept in `cargo` (the page posts it), then the page's own reaction
        /**
         * @param {any} row
         * @param {number} rowIndex
         */
        function activate(row, rowIndex) {
            if (!row) { return; }
            if (cargo) {
                cargo[keys.row_index] = rowIndex;
                if (data.colCode !== undefined) { cargo[keys.code] = row.data[data.colCode]; }
            }
            if (options.onActiveRow) { options.onActiveRow(row, rowIndex); }
        }

        const remPx = parseFloat(getComputedStyle(document.documentElement).fontSize);
        /** @type {Record<string, any>} */
        const gridOptions = {
            ...selectionOptions(!!options.keepSelected),
            rowData: data.rows,
            columnDefs: buildColumnDefs({
                colMeta: data.colMeta,
                columns: options.columns,
                present: data.rows.length ? new Set(Object.keys(data.rows[0])) : null,
                userLocale: data.locale,
                remPx,
            }),
        };

        if (options.restoreRow || options.onReady) {
            gridOptions.onGridReady = (params) => {
                if (options.restoreRow) {
                    const row = startRow(params.api, data, cargo ? (cargo[keys.row_index] ?? 0) : 0);
                    if (row) {
                        setTimeout(() => {
                            // in the middle of the view, with rows around it: the user may have scrolled it out of sight before [Ver log], [Editar]...
                            params.api.ensureIndexVisible(row.rowIndex, 'middle');
                            row.setSelected(true);
                            activate(row, row.rowIndex);
                        }, 20);
                    }
                }
                if (options.onReady) { options.onReady(params); }
            };
        }

        if (cargo || options.onActiveRow) {
            gridOptions.onCellFocused = (event) => {
                const hasRow = (event.rowIndex !== null) && !!event.api;
                const row = hasRow ? event.api.getDisplayedRowAtIndex(event.rowIndex) : null;
                activate(row, event.rowIndex);
            };
        }

        Object.assign(gridOptions, options.gridOptions);

        const api = agGrid.createGrid(document.getElementById(data.id), gridOptions);
        return { api, gridOptions, activate };
    }

    return { create, buildColumnDefs, decodeHtmlEntities, formatters, isoDate, isoDateTime, selectionOptions, startRow };
})();

// only in node: carranca/tools/canoa_ag_grid_test.js
if (typeof module !== 'undefined' && module.exports) { module.exports = CanoaAgGrid; }

//== eof
