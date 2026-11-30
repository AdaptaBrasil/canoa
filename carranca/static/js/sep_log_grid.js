/**
 * @preserve
 * sep_log_grid.js
 * version 0.2
 * 2026.07.18 -- 2026.11.30
 * Miguel Gastelumendi -- mgd
 *
 * The grid is built by CanoaAgGrid (canoa_ag_grid.js, loaded by the layout before this file);
 * read-only log: no cargo, no row actions.
*/
// @ts-check
/* cSpell:locale en pt-br
 */
/// <reference path="./ts-check.js" />

//-------------
//== Init
// done_at: the user's locale date and time, its column sized to that text (kind); the others flex.
CanoaAgGrid.create(Canoa.grid, {
    keepSelected: true,
    columns: { done_at: { kind: 'datetime' } },
});
//== eof
