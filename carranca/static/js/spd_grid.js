/**
 * @preserve
 * spd_grid.js
 * version 0.5
 * 2026.05.21 -- 2026.12.01
 * Miguel Gastelumendi -- mgd
 *
 * The grid is built by CanoaAgGrid (canoa_ag_grid.js, loaded before this file);
 * here are only this page's columns. The active row goes to `Canoa.grid.cargo` ([Editar], [Baixar]).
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
        id: { hide: true },
        spd_name: { flex: 4 },
        layer_name: { flex: 2 },
        layer_crs: { width: '7rem' },   // a short code, eg EPSG:4326
        layer_health: { kind: 'percent', flex: 2 },
        features_count: { kind: 'int', flex: 2 },
        attributes: { flex: 5 },        // a list of fields: the room the SRC gave up
    },
});
//== eof
