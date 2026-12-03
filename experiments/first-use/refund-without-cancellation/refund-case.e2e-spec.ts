// Copy beside Vendure's other core E2E specs. The generated UI adapter contains the pinned method bodies.
import { mergeConfig, OrderService } from '@vendure/core';
import { createTestEnvironment } from '@vendure/testing';
import gql from 'graphql-tag';
import { from, of, Subject } from 'rxjs';
import { writeFileSync } from 'node:fs';
import path from 'node:path';
import { afterAll, expect, it, vi } from 'vitest';
import { initialData } from '../../../e2e-common/e2e-initial-data';
import { testConfig, TEST_SETUP_TIMEOUT_MS } from '../../../e2e-common/test-config';
import { singleStageRefundablePaymentMethod as handler } from './fixtures/test-payment-methods';
import { ADD_ITEM_TO_ORDER } from './graphql/shop-definitions';
import { addPaymentToOrder, proceedToArrangingPayment } from './utils/test-order-utils';
import { RefundOrderDialogComponent, OrderDetailComponent, OrderDataService } from './refund-case-ui';

const snapshot = gql`query Snapshot($id: ID!) {
    order(id: $id) {
        id type active state nextStates currencyCode
        lines { id quantity orderPlacedQuantity proratedUnitPriceWithTax }
        shippingLines { id discountedPriceWithTax }
        payments { id amount method state transactionId refunds {
            id state total reason paymentId transactionId metadata lines { orderLineId quantity }
        } }
    }
}`;
const { server, shopClient, adminClient } = createTestEnvironment(
    mergeConfig(testConfig(), { paymentOptions: { paymentMethodHandlers: [handler] } }),
);
afterAll(() => server.destroy());

it('refunds one unit without cancelling either unit', async () => {
    await server.init({
        initialData: { ...initialData, paymentMethods: [{ name: handler.code, handler: { code: handler.code, arguments: [] } }] },
        productsCsvPath: path.join(__dirname, 'fixtures/e2e-products-full.csv'), customerCount: 1,
    });
    await adminClient.asSuperAdmin();
    const { customers } = await adminClient.query(gql`{ customers { items { emailAddress } } }`);
    await shopClient.asUserWithCredentials(customers.items[0].emailAddress, 'test');
    await shopClient.query(ADD_ITEM_TO_ORDER, { productVariantId: 'T_1', quantity: 2 });
    const orderId = await proceedToArrangingPayment(shopClient);
    await addPaymentToOrder(shopClient, handler);
    const { order: before } = await adminClient.query(snapshot, { id: orderId });
    expect(before).toMatchObject({ type: 'Regular', active: false, state: 'PaymentSettled' });
    expect(before.nextStates).toContain('Cancelled');
    expect(before.payments).toHaveLength(1);
    expect(before.lines).toHaveLength(1);
    const [payment] = before.payments;
    const [line] = before.lines;
    const amount = line.proratedUnitPriceWithTax;
    expect(payment).toMatchObject({ method: handler.code, state: 'Settled', refunds: [] });
    expect(line.quantity).toBe(2);
    expect(amount).toBeGreaterThan(0);
    expect(amount).toBeLessThan(payment.amount);

    // Spy calls through to the callback installed by the real fixture constructor.
    const service = server.app.get(OrderService);
    const cancelEntry = vi.spyOn(service, 'cancelOrder');
    const refundEntry = vi.spyOn(service, 'refundOrder');
    const callback = vi.spyOn(handler as any, 'createRefundFn');
    const dialogResult = new Subject();
    const requests: any[] = [];
    const provider = new OrderDataService();
    let mutation: Promise<any>;
    provider.baseDataService = { mutate(document, variables) {
        const name = document.definitions[0].name.value;
        requests.push({ name, variables });
        expect(name).toBe('RefundOrder');
        mutation = adminClient.query(document, variables);
        return from(mutation);
    } };
    const detail = new OrderDetailComponent();
    detail.modalService = { fromComponent(component, { locals }) {
        expect(component).toBe(RefundOrderDialogComponent);
        expect(locals.order).toBe(before);
        return dialogResult;
    } };
    detail.dataService = { order: provider };
    detail.notificationService = { success() {}, error(message) { throw new Error(message); } };
    detail.refetchOrder = () => of(before);
    detail.cancelOrRefund(before);
    const dialog = new RefundOrderDialogComponent({ translate: key => key });
    dialog.order = before;
    let inputs;
    dialog.resolveWith = value => { inputs = value; dialogResult.next(value); dialogResult.complete(); };
    dialog.ngOnInit();
    expect(dialog.lineCanBeRefundedOrCancelled(line)).toBe(true);
    expect(dialog.refundablePayments[0].selected).toBe(true);
    dialog.onRefundQuantityChange(line.id, 1);
    expect(dialog.lineQuantities[line.id].cancel).toBe(true);
    dialog.lineQuantities[line.id].cancel = false; // template checkbox's two-way binding
    dialog.reason = 'Customer request';
    expect(dialog.canSubmit()).toBe(true);
    dialog.select();
    expect(inputs.cancel).toEqual({ orderId, lines: [], cancelShipping: false, reason: dialog.reason });
    expect(inputs.refunds).toEqual([{ paymentId: payment.id, amount, lines: [{ orderLineId: line.id, quantity: 1 }],
        shipping: 0, adjustment: 0, reason: dialog.reason }]);
    expect(requests.map(r => r.name)).toEqual(['RefundOrder']);
    expect(requests[0].variables.input).toEqual(inputs.refunds[0]);
    const { refundOrder } = await mutation;
    expect(refundOrder).toMatchObject({ paymentId: payment.id, state: 'Settled', transactionId: 'abc123' });
    expect(callback).toHaveBeenCalledTimes(1);
    const [, input, received, order, paid, args, method] = callback.mock.calls[0];
    const returned = callback.mock.results[0].value;
    expect(cancelEntry).not.toHaveBeenCalled();
    expect(refundEntry).toHaveBeenCalledTimes(1);
    const serverInput = refundEntry.mock.calls[0][1];
    expect(serverInput).toEqual(input);
    expect(payment.id).toBe('T_' + paid.id);
    expect(orderId).toBe('T_' + order.id);
    expect(line.id).toBe('T_' + input.lines[0].orderLineId);
    expect(received).toBe(amount);
    expect(input.paymentId).toBe(paid.id);
    expect(input.lines[0].quantity).toBe(1);
    expect(method.handler.code).toBe(handler.code);
    expect(returned).toEqual({ state: 'Settled', transactionId: 'abc123', metadata: { amount } });
    const { order: after } = await adminClient.query(snapshot, { id: orderId });
    expect(after.state).toBe(before.state);
    expect(after.lines).toEqual(before.lines);
    expect(after.payments[0].refunds).toHaveLength(1);
    expect(after.payments[0].refunds[0]).toMatchObject({ id: refundOrder.id, paymentId: payment.id,
        total: amount, state: 'Settled', metadata: { amount }, lines: inputs.refunds[0].lines });
    const observation = { before, inputs, requests, server: { refundCalls: refundEntry.mock.calls.length,
        cancelCalls: cancelEntry.mock.calls.length, input: serverInput }, callback: { calls: callback.mock.calls.length, orderId: order.id, paymentId: paid.id,
        paymentTransactionId: paid.transactionId, method: paid.method, handlerCode: method.handler.code,
        input, amount: received, args, returned }, refundOrder, after };
    writeFileSync(process.env.REFUND_OBSERVATION!, JSON.stringify(observation, null, 2) + '\n');
}, TEST_SETUP_TIMEOUT_MS);
