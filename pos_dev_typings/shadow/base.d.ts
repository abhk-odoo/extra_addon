// Editor-only stand-in for related_models/base.js: the pos-dev-typings tsserver plugin makes the
// "./base" import of related_models/index.js resolve here. It extends the real
// class, so every member keeps its source and only the models collections get typed.
import { Base as JsBase } from "pos_real_src/app/models/related_models/base";
import { PosModel, PosModels } from "pos_models";

export declare class Base extends JsBase {
    model: PosModel<this>;
    get models(): PosModels;
}
//# sourceMappingURL=base.d.ts.map
