/**
 * @preserve
 * sep_grid.js
 * version 0.5
 * 2025.05.23 -- 2026.12.01
 * Miguel Gastelumendi -- mgd
 *
 * The grid is built by CanoaAgGrid (canoa_ag_grid.js, loaded before this file);
 * here are only this page's columns and its reaction to the active row: the dialog's icon and [Baixar].
 * The active row goes to `Canoa.grid.cargo` ([Editar], [Ver log], [Baixar]).
*/
// @ts-check
/* cSpell:locale en pt-br
 * cSpell:ignore mgmt
 */
/// <reference path="./ts-check.js" />

const icon = /** @type {HTMLImageElement} */ (document.getElementById(iconId));
const btnDownload = /** @type {HTMLButtonElement} */ (document.getElementById(btnDownloadId));

// the SEP's icon in the dialog's title; [Baixar] only for a SEP with spatial data
/** @param {any} row */
const onActiveRow = row => {
    if (icon && icon.src !== row.data.icon_file_name) { icon.src = row.data.icon_file_name; }
    if (btnDownload) { btnDownload.disabled = !row.data.spd_name; }
};

//-------------
//== Init
// `user_curr` (Gestor) is sent only to power users (sep_grid.py), so its column only when colMeta has it
const hasManager = Canoa.grid.colMeta.some(c => c.n === 'user_curr');
CanoaAgGrid.create(Canoa.grid, {
    restoreRow: true,
    onActiveRow,
    columns: {
        id: { hide: true },
        icon_file_name: { hide: true },
        scm_name: { flex: 3 },
        name: { flex: 3 },
        ...(hasManager ? { user_curr: { flex: 3 } } : {}),
        spd_name: { flex: 3 },
        visible: { kind: 'bool' },
    },
});
//== eof
