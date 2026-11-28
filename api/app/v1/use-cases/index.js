import { Ocr } from './ocr.js';
import { Assets } from './assets.js';
import { Auth } from './auth.js';

export const UseCases = (dependencies) => ({
  ...Ocr(dependencies),
  ...Assets(dependencies),
  ...Auth(dependencies),
});
