import { OcrService } from './ocr.service.js';
import { StorageService } from './storage.service.js';

export const Services = (deps) => ({
  ocr: OcrService(deps),
  storage: StorageService(deps),
});
