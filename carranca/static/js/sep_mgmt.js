/**
 * @preserve
 * sep_mgmt.js
 * version 0.5
 * 2024.10.18 -- 31, 2026.12.01
 * Miguel Gastelumendi -- mgd
 *
 * The grid is built by CanoaAgGrid (canoa_ag_grid.js, loaded before this file);
 * here is what is specific of this page: the [Gestor] column, editable, and the cargo of [Salvar] (doGridCargo).
 * Columns by name (`gridCols`, keys_values.py SepMgmtGridCols), not by their position in colMeta.
*/
// @ts-check
/* cSpell:locale en pt-br
 * cSpell:ignore mgmt
 */

/// <reference path="./ts-check.js" />

/** @type {any} */
let activeRow = null;
let removeCount = 0
let assignedList = /** @type {string[]} */([]);
const ignoreList = [itemNone];
const icon = /** @type {HTMLImageElement} */(document.getElementById(iconID))

// window.addEventListener('beforeunload', (event) => {
//     if (assignedList.length > 0) {
//         event.preventDefault();
//     }
// });

//-------------
// == [Gestor]: the manager, edited with a list of the users
/** @type {Record<string, any>} */
const userNewColDef = {
    editable: true,
    cellClass: 'grd-col-sep_new',
    cellClassRules: {
        'grid-item-remove': (/** @type {any} */ params) => ((params.value === itemNone) && (params.value !== params.data[colUserCurr])),
        'grid-item-none': (/** @type {any} */ params) => ((params.value === itemNone) && (params.value === params.data[colUserCurr])),
        'grid-item-changed': (/** @type {any} */ params) => ((params.value !== itemNone) && (params.value !== params.data[colUserCurr])),
    },
    cellEditor: 'agSelectCellEditor',
    cellEditorParams: (/** @type {any} */ params) => {
        const user = params.data[colUserNew]
        let lst = [...userList].filter(a => a !== user || a === itemNone);
        return { values: lst };
    },
    valueSetter: (/** @type {any} */ params) => {
        const oldValue = params.oldValue;
        const newValue = params.newValue;
        if (newValue === oldValue) return false;

        if (!ignoreList.includes(oldValue)) {
            need_refresh(params.api, oldValue) // remove back-color
            assignedList = assignedList.filter(item => item !== oldValue);
        }
        if (!ignoreList.includes(newValue)) {
            assignedList.push(newValue)
            need_refresh(params.api, newValue) // set back-color
        }
        if (oldValue === itemNone) { removeCount--; }
        if (newValue === itemNone) { removeCount++; }
        params.data[colUserNew] = newValue;
        btnGridSubmit.disabled = (assignedList.length == 0) && (removeCount == 0);
        Canoa.dataModified = !btnGridSubmit.disabled;

        return true;
    }
};

//-------------
//== Init
// the dialog's icon follows the active row; [Ver log] uses it
/** @param {any} row */
const onActiveRow = row => {
    activeRow = row;
    if (icon && (icon.src != row.data[gridCols.icon_url])) { icon.src = row.data[gridCols.icon_url]; }
};

const { api } = CanoaAgGrid.create(Canoa.grid, {
    restoreRow: true,
    onActiveRow,
    // ready to edit: the focus on the first row's [Gestor] (after restoreRow selected it)
    onReady: (/** @type {any} */ params) => { setTimeout(() => { params.api.setFocusedCell(0, colUserNew); }, 40); },
    columns: {
        [gridCols.sep_id]: { hide: true },
        [gridCols.icon_url]: { hide: true },
        [gridCols.usr_curr]: { hide: true },
        [gridCols.sep_fn]: { flex: 6 },
        [gridCols.usr_new]: { flex: 4, colDef: userNewColDef },
        [gridCols.set_at]: { kind: 'date' },
        [gridCols.visible]: { kind: 'bool' },
    },
});

//-------------
// == Actions
const gotoSepLog = () => {
    if (!activeRow) { return; }
    window.location.href = logRoutePrefix + activeRow.data.sep_code + '?from=sep_mgmt';
}
//-------------
const doGridCargo = () => {
    api.stopEditing();
    const elResponse = /** @type {HTMLInputElement} */(document.getElementById(respID));
    if (!elResponse) { return false; }
    // TODO Error msg
    /** @type {Array<Object>} */
    const payLoad = [];
    api.forEachNode((/** @type {any} */ node) => {
        if (node.data && (node.data[colUserNew] !== node.data[colUserCurr])) {
            payLoad.push(node.data);
        }
    });
    const cargo = JSON.stringify(
        { // se carranca/private/sep_mgmt_save.py that parses the cargo
            [cargoKeys.actions]: { [cargoKeys.none]: itemNone },
            [cargoKeys.cargo]: payLoad,
        }
    );
    elResponse.value = cargo
    Canoa.dataModified = false;
    // assignedList = [] // don't ask on leave
    return true
}
//-------------
/**
 * @param {any} api
 * @param {string} value
 */
const need_refresh = (api, value) => {
    if (assignedList.includes(value)) {
        setTimeout(() => { api.refreshCells({ columns: [colUserNew], force: true }) }, 0)
    }
};

// eof
