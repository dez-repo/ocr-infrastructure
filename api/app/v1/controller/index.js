import { PostOcr } from './post-ocr.controller.js';
import { GetOcr } from './get-ocr.controller.js';
import { GetOcrList } from './get-ocr-list.controller.js';
import { PostAsset } from './post-asset.controller.js';
import { GetAsset } from './get-asset.controller.js';
import { GetAssets } from './get-assets.controller.js';
import { PutAsset } from './put-asset.controller.js';
import { DeleteAsset } from './delete-asset.controller.js';
import { GetAssetTelemetry } from './get-asset-telemetry.controller.js';
import { PostLogin } from './post-login.controller.js';

export const Controllers = (dependencies) => ({
  postOcr: PostOcr(dependencies),
  getOcr: GetOcr(dependencies),
  getOcrList: GetOcrList(dependencies),
  postAsset: PostAsset(dependencies),
  getAsset: GetAsset(dependencies),
  getAssets: GetAssets(dependencies),
  putAsset: PutAsset(dependencies),
  deleteAsset: DeleteAsset(dependencies),
  getAssetTelemetry: GetAssetTelemetry(dependencies),
  postLogin: PostLogin(dependencies),
});
