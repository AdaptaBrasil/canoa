
/**
 * @preserve
 * received_files_mgmt.js
 * version 0.5
 * 2024.10.18 -- 31, 2025.03, 2026.12.01
 * Miguel Gastelumendi -- mgd
 *
 * The grid is built by CanoaAgGrid (canoa_ag_grid.js, loaded before this file);
 * here are only this page's columns, its file filter and, in the template, setActiveRow (the download buttons).
*/
// @ts-check
/* cSpell:locale en pt-br
 * cSpell:ignore Rprt gridOptions
 */

/// <reference path="./ts-check.js" />

class FileAvailableFilter {
    /* this code was provided by Gemini */
    init = (params) => {
        this.params = params;
        this.setupGui();
    }

    setupGui = () => {
        this.gui = document.createElement('div');
        this.gui.innerHTML = `
            <div style="padding: 4px;">
                <div class="ag-filter-body-wrapper">
                    <label style="display: block; margin-bottom: 5px;">
                        <input type="radio" name="foundFilter" value="all" checked> Todos
                    </label>
                    <label>
                        <input type="radio" name="foundFilter" value="found"> Disponíveis
                    </label>
                </div>
            </div>
        `;

        this.rbAll = this.gui.querySelector('input[value="all"]');
        this.rbFound = this.gui.querySelector('input[value="found"]');
        this.rbAll.addEventListener('change', this.onRbChanged);
        this.rbFound.addEventListener('change', this.onRbChanged);
    }
    onRbChanged = () => this.params.filterChangedCallback();
    getGui = () => this.gui;
    doesFilterPass = (params) => this.rbFound.checked ? params.data.report_found || params.data.data_f_found : true
    isFilterActive = () => this.rbFound.checked;
    getModel = () => this.isFilterActive() ? { state: 'found' } : null;
    setModel = (model) => {
        if (model?.state === 'found') {
            this.rbFound.checked = true;
        } else {
            this.rbAll.checked = true;
        }
        this.onRbChanged();
    }
}

//-------------
//== Init
// `when` as a Date (not the ISO text): ag-grid's filter then is a date filter, and the sort is by time
Canoa.grid.rows = Canoa.grid.rows.map((/** @type {any} */ item) => ({ ...item, when: item.when ? new Date(item.when) : null }));

// a file that is no longer on the disk (neither the data file nor its report): greyed
/** @param {any} params */
const isFileMissing = params => !!params.data && !(params.data.report_found || params.data.data_f_found);

CanoaAgGrid.create(Canoa.grid, {
    restoreRow: true,
    onActiveRow: setActiveRow,
    columns: {
        id: { hide: true },
        data_f_found: { hide: true },
        report_found: { hide: true },
        sep: { flex: 3, colDef: { cellClassRules: { 'grid-item-none': params => params.value == itemNone } } },
        file_name: { flex: 2, colDef: { cellClassRules: { 'grid-item-none': isFileMissing }, filter: FileAvailableFilter } },
        // user_name and receipt: the one with an empty header in colMetaInfo is hidden by the module
        user_name: { width: 200 },
        receipt: { width: 200 },
        when: { kind: 'datetime', colDef: { filter: true } },
        errors: { kind: 'right', width: 'header' },
        warns: { kind: 'right', width: 'header' },
    },
});


// eof