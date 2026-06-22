import { Ocr } from './ocr.js';

export const UseCases = (dependencies) => ({
  ...Ocr(dependencies),
});
