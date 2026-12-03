/**
 * @preserve
 * log_file_grid.js
 * version 0.1
 * 2026.12.03
 * Miguel Gastelumendi -- mgd
 *
 * The grid is built by CanoaAgGrid (canoa_ag_grid.js, loaded before this file);
 * here are only this page's columns. The active row goes to `Canoa.grid.cargo` ([Baixar]).
*/
// @ts-check
/* cSpell:locale en pt-br
 */
/// <reference path="./ts-check.js" />

//-------------
//== Init
CanoaAgGrid.create(Canoa.grid, {
    restoreRow: true,
    columns: {
        name: { flex: 3 },
        modified: { kind: 'iso-datetime' },
        size_kb: { kind: 'decimal', width: 'header' },
        in_use: { kind: 'bool' },   // the app's current log
    },
});
//== eof
