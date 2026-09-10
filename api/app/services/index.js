import { OcrService } from './ocr.service.js';
import { StorageService } from './storage.service.js';
import { TwinService } from './twin.service.js';

export const Services = (deps) => ({
  ocr: OcrService(deps),
  storage: StorageService(deps),
  twin: TwinService(deps),
});
