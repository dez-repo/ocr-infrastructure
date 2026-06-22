import { PostOcr } from './post-ocr.controller.js';
import { GetOcr } from './get-ocr.controller.js';

export const Controllers = (dependencies) => ({
  postOcr: PostOcr(dependencies),
  getOcr: GetOcr(dependencies),
});
