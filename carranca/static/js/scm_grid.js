/**
 * @preserve
 * scm_grid.js
 * version 0.5
 * 2025.05.23 -- 2026.12.01
 * Miguel Gastelumendi -- mgd
 *
 * The grid is built by CanoaAgGrid (canoa_ag_grid.js, loaded before this file);
 * here are only this page's columns. The active row goes to `Canoa.grid.cargo` ([Editar]).
*/
// @ts-check
/* cSpell:locale en pt-br
 */
/// <reference path="./ts-check.js" />

// the schema's color, as a swatch at the left of its value
/** @param {any} params */
const colorSwatch = params => ({ boxShadow: `inset 4em 0 0 ${params.value}`, paddingLeft: '4.3em' });

//-------------
//== Init
CanoaAgGrid.create(Canoa.grid, {
    restoreRow: true,
    keepSelected: true,
    columns: {
        id: { hide: true },
        name: { flex: 2 },
        color: { width: 200, colDef: { resizable: true, cellStyle: colorSwatch } },
        visible: { kind: 'bool' },
        sep_v2t: { kind: 'int', flex: 2 },
    },
});
//== eof
