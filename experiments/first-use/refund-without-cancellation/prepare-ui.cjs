// Run with a clean, installed Vendure v3.5.0 checkout as the current directory.
const fs = require('node:fs');
const path = require('node:path');
const { createRequire } = require('node:module');
const req = createRequire(path.resolve('package.json'));
const ts = req('typescript');
const { execFileSync } = require('node:child_process');
const revision = '534e6003534f74761e82de1b8c6061cba89945d1';
if (execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8' }).trim() !== revision) {
    throw new Error('Expected Vendure v3.5.0');
}
const ui = 'packages/admin-ui/src/lib/';
const order = ui + 'order/src/';
const data = ui + 'core/src/data/';
const defs = data + 'definitions/order-definitions.ts';
function declarations(file) {
    const contents = execFileSync('git', ['show', revision + ':' + file], { encoding: 'utf8' });
    return ts.createSourceFile(file, contents, ts.ScriptTarget.Latest, true).statements;
}
function methods(file, name, selected) {
    const cls = declarations(file).find(s => ts.isClassDeclaration(s) && s.name.text === name);
    const members = selected ? selected.map(key => {
        const member = cls.members.find(m => m.name?.getText() === key);
        if (!member) throw new Error(name + '.' + key);
        return member;
    }) : cls.members;
    return 'export class ' + name + ' {\n' + members.map(m => m.getText()).join('\n') + '\n}';
}
function declaration(file, name) {
    const node = declarations(file).find(s => s.name?.text === name ||
        s.declarationList?.declarations.some(d => d.name.text === name));
    if (!node) throw new Error(file + ' ' + name);
    return node.getText();
}
const code = [
    `import gql from 'graphql-tag';
     import { of, forkJoin, switchMap, map } from 'rxjs';
     import { summate } from '@vendure/common/lib/shared-utils';
     const _ = (s: string) => s;
     const getAppConfig = () => ({});
     const Validators = { min: () => null, max: () => null };
     class FormControl {
         constructor(public value: number, options: unknown) {}
         setValue(value: number) { this.value = value; }
     }
     const CANCEL_ORDER = { definitions: [{ name: { value: 'CancelOrder' } }] };`,
    declaration(data + 'definitions/shared-definitions.ts', 'ERROR_RESULT_FRAGMENT'),
    declaration(defs, 'REFUND_FRAGMENT'), declaration(defs, 'REFUND_ORDER'),
    declaration(order + 'common/get-refundable-payments.ts', 'getRefundablePayments'),
    methods(order + 'components/refund-order-dialog/refund-order-dialog.component.ts', 'RefundOrderDialogComponent'),
    methods(order + 'components/order-detail/order-detail.component.ts', 'OrderDetailComponent',
        ['orderHasSettledPayments', 'cancelOrRefund', 'refundOrder']),
    methods(data + 'providers/order-data.service.ts', 'OrderDataService', ['cancelOrder', 'refundOrder']),
];
fs.writeFileSync('packages/core/e2e/refund-case-ui.ts', code.join('\n\n'), { flag: 'wx' });
