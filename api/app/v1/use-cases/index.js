import { Ocr } from './ocr.js';
import { Assets } from './assets.js';

export const UseCases = (dependencies) => ({
  ...Ocr(dependencies),
  ...Assets(dependencies),
});
