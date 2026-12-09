// Types the PoS models collection without touching the PoS source: the data plugin
// builds it with proxy(models), so an overload matching the Models class returns it typed.
import { PosModels } from "pos_models";

declare module "@odoo/owl" {
    export function proxy<T extends { loadConnectedData: unknown; connectNewData: unknown }>(target: T): PosModels;
}
