declare module "pos_models" {
    // Python model name to its collection, filled by pos_models.generated.d.ts.
    export interface PosModels {}

    // Collection API of one model, created in createRelatedModels.
    export interface PosModel<T> {
        readonly name: string;
        readonly models: PosModels;
        readonly fields: Record<string, any>;
        readonly orderedRecords: T[];
        readonly length: number;
        exists(id: number | string): boolean;
        create(vals: object): T;
        createMany(valsList: object[]): T[];
        deserialize(vals: object): T;
        update(record: T, vals: object, opts?: object): void;
        delete(record: T, opts?: object): any;
        deleteMany(records: T[], opts?: object): any[];
        read(id: number | string): T | undefined;
        readFirst(): T | undefined;
        readBy(key: string, value: any): T | T[] | undefined;
        readAll(): T[];
        readAllBy(key: string): Record<string, T | T[]>;
        readMany(ids: (number | string)[]): T[];
        get(id: number | string): T | undefined;
        getFirst(): T | undefined;
        getBy(key: string, value: any): T | T[] | undefined;
        getAll(): T[];
        getAllBy(key: string): Record<string, T | T[]>;
        getAllIds(): (number | string)[];
        getIterator(): IterableIterator<T>;
        map<U>(fn: (record: T, index: number) => U): U[];
        reduce<U>(fn: (acc: U, record: T, index: number) => U, initialValue: U): U;
        flatMap<U>(fn: (record: T, index: number) => U | U[]): U[];
        forEach(fn: (record: T, index: number) => void): void;
        some(fn: (record: T, index: number) => boolean): boolean;
        every(fn: (record: T, index: number) => boolean): boolean;
        find(fn: (record: T, index: number) => boolean): T | undefined;
        filter(fn: (record: T, index: number) => boolean): T[];
        sort(fn?: (a: T, b: T) => number): T[];
        indexOf(record: T): number;
        getParentFields(): object[];
        toRaw(): this;
        addEventListener(event: string, callback: (data: any) => void): () => boolean;
        triggerEvents(event: string, data: any): void;
    }
}
//# sourceMappingURL=models.d.ts.map
