/**
 * canoa_ag_grid_test.js
 * Tests of static/js/canoa_ag_grid.js, no browser needed (a fake `agGrid` and `document`).
 *
 * Usage:  node carranca/tools/canoa_ag_grid_test.js
 *
 * mgd + Anthropic Claude -- 2026-11-10 -- 2026-11-16
 */
const assert = require('node:assert/strict');
const path = require('node:path');

const CanoaAgGrid = require(path.join(__dirname, '..', 'static', 'js', 'canoa_ag_grid.js'));
const { buildColumnDefs, decodeHtmlEntities, formatters, isoDate, isoDateTime, selectionOptions } = CanoaAgGrid;

let count = 0;
const test = (name, fn) => { fn(); count++; console.log('  ok  ', name); };
const testAsync = async (name, fn) => { await fn(); count++; console.log('  ok  ', name); };

const fakeDoc = {
    createElement: () => ({
        set innerHTML(v) { this._v = v.replace('&ccedil;', 'ç').replace('&atilde;', 'ã').replace('&iacute;', 'í'); },
        get value() { return this._v; },
    }),
};

// -- decodeHtmlEntities ------------------------------------------------------------------------------------
test('decode: plain text does not touch the DOM', () => {
    const boom = { createElement: () => { throw new Error('the DOM must not be used'); } };
    assert.equal(decodeHtmlEntities('Nome', boom), 'Nome');
    assert.equal(decodeHtmlEntities('a & b', boom), 'a & b');   // & without ;
    assert.equal(decodeHtmlEntities('a; b', boom), 'a; b');     // ; without &
    assert.equal(decodeHtmlEntities('', boom), '');
});
test('decode: an entity goes through the DOM; without a document it is returned as is', () => {
    assert.equal(decodeHtmlEntities('Opera&ccedil;&atilde;o', fakeDoc), 'Operação');
    assert.equal(decodeHtmlEntities('Opera&ccedil;&atilde;o', null), 'Opera&ccedil;&atilde;o');
});

// -- formats -----------------------------------------------------------------------------------------------
test('iso dates use local time and are not locale dependent', () => {
    const d = new Date(2026, 10, 7, 20, 22);  // local 2026-11-07 20:22
    assert.equal(isoDate(d), '2026-11-07');
    assert.equal(isoDateTime(d), '2026-11-07 20:22');
    assert.equal(isoDate(new Date(2026, 0, 2, 0, 5)), '2026-01-02');  // near midnight: no shift to the adjacent day
    assert.equal(isoDate(null), '');
    assert.equal(isoDateTime(''), '');
});
test('int, decimal, percent, date, datetime', () => {
    const f = formatters('pt-BR');
    assert.equal(f.int(87880), '87.880');
    assert.equal(f.int(null), '');
    assert.equal(f.decimal(2.44), '2,4');
    assert.equal(f.decimal(120), '120,0');      // always one decimal
    assert.equal(f.decimal(1234.56), '1.234,6');
    assert.equal(f.decimal(null), '');
    assert.equal(f.percent(87.4), '87%');
    assert.equal(f.percent(undefined), '');
    assert.equal(f.date(new Date(2026, 10, 7)), '07/11/2026');
    assert.equal(f.date(''), '');
    assert.equal(f.datetime(new Date(2026, 10, 7, 20, 22, 59)), '07/11/2026 20:22');   // a space, no comma, no seconds
});

// -- buildColumnDefs ---------------------------------------------------------------------------------------
const meta = [
    { n: 'id', h: '' },
    { n: 'name', h: 'Nome' },
    { n: 'qty', h: 'Quantidade' },
    { n: 'done_at', h: 'Opera&ccedil;&atilde;o' },
    { n: 'visible', h: 'Vis&iacute;vel' },
];
const base = { colMeta: meta, userLocale: 'pt-BR', remPx: 16, decode: t => decodeHtmlEntities(t, fakeDoc) };

test('columns: empty header is hidden, others flex 1, headers decoded', () => {
    const defs = buildColumnDefs(base);
    assert.equal(defs.length, 5);
    assert.deepEqual(defs[0], { field: 'id', headerName: '', hide: true });
    assert.deepEqual(defs[1], { field: 'name', headerName: 'Nome', flex: 1, minWidth: 128 });   // default 8rem
    assert.equal(defs[3].headerName, 'Operação');
});
test('columns: kinds, sizing and the colDef override (merged last)', () => {
    const defs = buildColumnDefs({
        ...base,
        columns: {
            name: { flex: 4 },
            qty: { kind: 'int', width: 'header' },
            done_at: { kind: 'iso-datetime', width: '16rem', wrap: true },
            visible: { kind: 'center', colDef: { flex: 5, headerName: 'X' } },
        },
    });
    assert.equal(defs[1].flex, 4);
    assert.equal(defs[2].type, 'numericColumn');
    assert.equal(defs[2].width, 16 * 'Quantidade'.length);
    assert.equal(defs[2].maxWidth, defs[2].width);
    assert.equal(defs[2].valueFormatter({ value: 1234 }), '1.234');
    assert.equal(defs[3].width, 256);
    assert.equal(defs[3].wrapHeaderText, true);
    assert.equal(defs[3].valueFormatter({ value: new Date(2026, 10, 7, 20, 22) }), '2026-11-07 20:22');
    assert.equal(defs[4].headerClass, 'grd-header-center');
    assert.equal(defs[4].flex, 5);
    assert.equal(defs[4].headerName, 'X');
});
test('columns: hide, a px width, unknown names and kinds', () => {
    const warns = [];
    const defs = buildColumnDefs({
        ...base, warn: m => warns.push(m),
        columns: { name: { hide: true }, qty: { width: 120 }, nope: {} },
    });
    assert.deepEqual(defs.map(d => d.field), ['id', 'name', 'qty', 'done_at', 'visible']);   // colMeta order
    assert.equal(defs[1].hide, true);
    assert.equal(defs[2].width, 120);
    assert.equal(defs[2].flex, undefined);   // width or flex, never both
    assert.deepEqual(warns, ['CanoaAgGrid: [nope] is not in colMeta, ignored.']);
    assert.throws(() => buildColumnDefs({ ...base, columns: { qty: { kind: 'bogus' } } }), /unknown column kind \[bogus\]/);
});
test('columns: a flex column has a minWidth (default 8rem, or the page\'s), a fixed one has none', () => {
    const defs = buildColumnDefs({
        ...base,
        columns: { name: { flex: 2, minWidth: '14rem' }, qty: { minWidth: 100 }, done_at: { width: '16rem' } },
    });
    assert.equal(defs[1].minWidth, 224);
    assert.equal(defs[2].minWidth, 100);
    assert.equal(defs[3].minWidth, undefined);
    assert.equal(defs[4].minWidth, 128);
});
test('columns: a date kind without width or flex is fixed to its text; the page\'s width or flex wins', () => {
    const defs = buildColumnDefs({
        ...base,
        columns: { name: { kind: 'iso-date' }, qty: { kind: 'iso-datetime', wrap: true }, done_at: { kind: 'iso-datetime', flex: 2 } },
    });
    assert.equal(defs[1].width, Math.round(16 * (0.5 * 10 + 2.25)));   // 2025-12-07
    assert.equal(defs[2].width, Math.round(16 * (0.5 * 16 + 2.25)));   // 2025-12-07 19:06
    assert.equal(defs[2].maxWidth, defs[2].width);
    assert.equal(defs[2].wrapHeaderText, true);
    assert.equal(defs[3].flex, 2);
    assert.equal(defs[3].width, undefined);
});
test('columns: a bool is centered and fixed to its header, or to `false` if the header is shorter', () => {
    const defs = buildColumnDefs({
        ...base,
        columns: { visible: { kind: 'bool' }, name: { kind: 'bool' }, qty: { kind: 'bool', width: '9rem' } },
    });
    const visible = defs[4];   // header "Visível" (decoded), 7 chars
    assert.equal(visible.headerClass, 'grd-header-center');
    assert.equal(visible.width, Math.round(16 * (0.5 * 7 + 2.25)));
    assert.equal(visible.maxWidth, visible.width);
    assert.equal(visible.flex, undefined);
    assert.equal(defs[1].width, Math.round(16 * (0.5 * 5 + 2.25)));   // "Nome" is shorter than "false"
    assert.equal(defs[2].width, 9 * 16);   // the page's width wins
});
test('columns: a colMeta column that the rows do not have is left out', () => {
    const defs = buildColumnDefs({ ...base, present: new Set(['id', 'name', 'visible']) });
    assert.deepEqual(defs.map(d => d.field), ['id', 'name', 'visible']);
    assert.equal(buildColumnDefs({ ...base, present: null }).length, 5);   // no rows: all of them
});
test('selection options: the one place of the syntax', () => {
    assert.deepEqual(selectionOptions(false), {
        rowSelection: { mode: 'singleRow', checkboxes: false, enableClickSelection: true },
    });
    assert.deepEqual(selectionOptions(true), {
        rowSelection: { mode: 'singleRow', checkboxes: false, enableClickSelection: 'enableSelection' },
    });
});

// -- create (fake agGrid and document) -----------------------------------------------------------------------
const fakeGrid = () => {
    const rows = [0, 1, 2].map(i => ({
        rowIndex: i, data: { id: `code${i}` }, selected: false, setSelected(v) { this.selected = v; },
    }));
    const api = {
        visible: null,  // the last ensureIndexVisible
        getDisplayedRowAtIndex: i => rows[i] ?? null,
        forEachNodeAfterFilterAndSort: fn => rows.forEach(fn),
        ensureIndexVisible(i, position) { this.visible = [i, position]; },
    };
    return { rows, api };
};
// the browser's own globals (fakes); the data of the grid is not a global, it is the first argument of create()
const setBrowser = () => {
    globalThis.document = { documentElement: {}, getElementById: id => ({ id }), createElement: fakeDoc.createElement };
    globalThis.getComputedStyle = () => ({ fontSize: '16px' });
    globalThis.created = null;
    globalThis.agGrid = { createGrid: (el, options) => { globalThis.created = { el, options }; return { fake: true }; } };
};
// what the layout writes as `Canoa.grid` (here, of a grid that posts its active row)
const newData = () => ({
    id: 'ag-grid-id',
    colMeta: meta,
    rows: [0, 1, 2].map(i => ({ id: `code${i}`, name: `n${i}`, qty: i, done_at: null, visible: true })),
    locale: 'pt-BR',
    colCode: 'id',
    cargoKeys: { row_index: 'row_index', code: 'code' },
    cargo: { row_index: 1, code: '' },
});

(async () => {
    await testAsync('create: the data of the grid is required', async () => {
        setBrowser();
        assert.throws(() => CanoaAgGrid.create(undefined), /the data of the grid is missing/);
        assert.equal(created, null);
    });
    await testAsync('create: restoreRow selects the row of the cargo and keeps it there', async () => {
        setBrowser();
        const data = newData();
        const { cargo } = data;
        const seen = [];
        const { api } = CanoaAgGrid.create(data, {
            restoreRow: true, keepSelected: true, onActiveRow: (row, ix) => seen.push([row.data.id, ix]),
        });
        assert.deepEqual(api, { fake: true });
        assert.equal(created.el.id, 'ag-grid-id');
        assert.equal(created.options.rowSelection.mode, 'singleRow');
        assert.equal(created.options.rowSelection.enableClickSelection, 'enableSelection');
        assert.equal(created.options.columnDefs.length, 5);

        const { rows, api: fakeApi } = fakeGrid();
        created.options.onGridReady({ api: fakeApi });
        await new Promise(r => setTimeout(r, 50));
        assert.equal(rows[1].selected, true);
        assert.deepEqual(cargo, { row_index: 1, code: 'code1' });
        assert.deepEqual(seen, [['code1', 1]]);
    });
    await testAsync('create: restoreRow without a row index in the cargo selects the first row', async () => {
        setBrowser();
        const data = newData();
        const { cargo } = data;
        delete cargo.row_index;
        CanoaAgGrid.create(data, { restoreRow: true });
        const { rows, api: fakeApi } = fakeGrid();
        created.options.onGridReady({ api: fakeApi });
        await new Promise(r => setTimeout(r, 50));
        assert.equal(rows[0].selected, true);
        assert.deepEqual(cargo, { row_index: 0, code: 'code0' });
    });
    await testAsync('create: onCellFocused tracks the active row; a null row changes nothing', async () => {
        setBrowser();
        const data = newData();
        const { cargo } = data;
        CanoaAgGrid.create(data);
        const { api: fakeApi } = fakeGrid();
        created.options.onCellFocused({ api: fakeApi, rowIndex: 2 });
        assert.deepEqual(cargo, { row_index: 2, code: 'code2' });
        created.options.onCellFocused({ api: fakeApi, rowIndex: null });
        assert.deepEqual(cargo, { row_index: 2, code: 'code2' });
    });
    await testAsync('create: a grid without cargo (read only) has no tracking, and gridOptions go last', async () => {
        setBrowser();
        const data = newData();
        delete data.cargo;
        const onSelectionChanged = () => { };
        CanoaAgGrid.create(data, { gridOptions: { onSelectionChanged, rowSelection: 'multiple' } });
        assert.equal(created.options.onCellFocused, undefined);
        assert.equal(created.options.onGridReady, undefined);
        assert.equal(created.options.onSelectionChanged, onSelectionChanged);
        assert.equal(created.options.rowSelection, 'multiple');
    });
    await testAsync('create: restoreRow without cargo uses the first row; onReady runs after', async () => {
        setBrowser();
        const data = newData();
        delete data.cargo;
        let ready = false;
        CanoaAgGrid.create(data, { restoreRow: true, onReady: () => { ready = true; } });
        const { rows, api: fakeApi } = fakeGrid();
        created.options.onGridReady({ api: fakeApi });
        await new Promise(r => setTimeout(r, 50));
        assert.equal(rows[0].selected, true);
        assert.equal(ready, true);
    });

    await testAsync('create: restoreRow starts on the row of activeCode (by code, not by the cargo index) and shows it', async () => {
        setBrowser();
        const data = newData();
        data.activeCode = 'code2';  // cargo.row_index is 1: the code wins
        const { cargo } = data;
        CanoaAgGrid.create(data, { restoreRow: true });
        const { rows, api: fakeApi } = fakeGrid();
        created.options.onGridReady({ api: fakeApi });
        await new Promise(r => setTimeout(r, 50));
        assert.equal(rows[2].selected, true);
        assert.equal(rows[1].selected, false);
        assert.deepEqual(fakeApi.visible, [2, 'middle']);
        assert.deepEqual(cargo, { row_index: 2, code: 'code2' });
    });
    await testAsync('create: an activeCode that is not in the grid (eg deleted) falls back to the cargo index', async () => {
        setBrowser();
        const data = newData();
        data.activeCode = 'gone';
        CanoaAgGrid.create(data, { restoreRow: true });
        const { rows, api: fakeApi } = fakeGrid();
        created.options.onGridReady({ api: fakeApi });
        await new Promise(r => setTimeout(r, 50));
        assert.equal(rows[1].selected, true);
    });
    test('startRow: no rows, no row; a code is compared as text (a number id)', () => {
        const empty = { getDisplayedRowAtIndex: () => null, forEachNodeAfterFilterAndSort: () => { } };
        assert.equal(CanoaAgGrid.startRow(empty, { activeCode: 'x', colCode: 'id' }, 0), null);
        const rows = [{ rowIndex: 0, data: { id: 7 } }, { rowIndex: 1, data: { id: 8 } }];
        const api = { getDisplayedRowAtIndex: i => rows[i], forEachNodeAfterFilterAndSort: fn => rows.forEach(fn) };
        assert.equal(CanoaAgGrid.startRow(api, { activeCode: '8', colCode: 'id' }, 0), rows[1]);
        assert.equal(CanoaAgGrid.startRow(api, { activeCode: '', colCode: 'id' }, 0), rows[0]);
    });

    console.log(`\n${count} tests passed`);
})().catch(e => { console.error(e); process.exit(1); });
