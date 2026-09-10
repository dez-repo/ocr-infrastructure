// Placas sem código identificável são arquivadas sob um prefixo neutro.
const UNIDENTIFIED_PREFIX = 'unidentified';

export const Ocr = (dependencies) => {
  const {
    logger,
    randomUUID,
    repositories: { ocrJobs: OcrJobsRepository },
    services: { ocr, storage },
  } = dependencies;

  logger.trace('UseCase::Ocr - start');

  const buildKey = (prefix, jobId, name) => `${prefix}/${jobId}/${name}`;

  const isOcrFailure = (err) => Boolean(err.message?.includes('ocr-processor'));

  // O código escolhido pelo operador vence; sem ele, vale o código lido na placa.
  const resolveAsset = (manualCode, fields) => {
    const hasManualCode = Boolean(manualCode);
    if (hasManualCode) return { assetCode: manualCode, identifiedBy: 'manual' };

    const readCode = fields?.asset_code;
    const hasReadCode = Boolean(readCode);
    if (hasReadCode) return { assetCode: readCode, identifiedBy: 'ocr' };

    return { assetCode: null, identifiedBy: 'none' };
  };

  const toJobSummary = (job) => ({
    id: job._id,
    assetCode: job.assetCode,
    identifiedBy: job.identifiedBy ?? 'manual',
    status: job.status,
    fields: job.fields,
    location: job.location ?? null,
    operator: job.operator ?? null,
    createdAt: job.createdAt,
  });

  const processPlate = async ({ data, onFinish }) => {
    const { assetCode: manualCode, imageBase64, contentType, rotation, location, operator } = data;

    try {
      const jobId = randomUUID();

      const result = await ocr.process({ imageBase64, rotation });
      const { text, fields, processed_image_base64: processedImage } = result;
      const { assetCode, identifiedBy } = resolveAsset(manualCode, fields);

      const prefix = assetCode || UNIDENTIFIED_PREFIX;
      const originalKey = buildKey(prefix, jobId, 'original');
      const processedKey = buildKey(prefix, jobId, 'processed.png');

      await Promise.all([
        storage.uploadOriginal({ key: originalKey, body: imageBase64, contentType }),
        storage.uploadProcessed({ key: processedKey, body: processedImage }),
      ]);

      const job = {
        _id: jobId,
        assetCode,
        identifiedBy,
        status: 'completed',
        text,
        fields,
        location: location ?? null,
        operator: operator ?? null,
        originalKey,
        processedKey,
        createdAt: new Date().toISOString(),
      };
      await OcrJobsRepository.insertOne(job);

      return onFinish.CREATED({ ...toJobSummary(job), text });
    } catch (err) {
      logger.error(err.stack);

      const ocrFailed = isOcrFailure(err);
      if (ocrFailed) {
        return onFinish.FAILED_DEPENDENCY('OCR processing failed');
      }

      return onFinish.SERVICE_UNAVAILABLE('Could not process plate');
    }
  };

  const listJobs = async ({ data, onFinish }) => {
    const { assetCode } = data;

    try {
      const hasFilter = Boolean(assetCode);
      const query = hasFilter ? { assetCode } : {};

      const jobs = await OcrJobsRepository.find(query);

      return onFinish.OK(jobs.map(toJobSummary));
    } catch (err) {
      logger.error(err.stack);
      return onFinish.SERVICE_UNAVAILABLE('Could not list jobs');
    }
  };

  const getJob = async ({ data, onFinish }) => {
    const { id } = data;

    try {
      const job = await OcrJobsRepository.findOne({ _id: id });

      const isMissing = !job;
      if (isMissing) {
        logger.warn(`job not found - ${id}`);
        return onFinish.NOT_FOUND('Job not found');
      }

      const [originalUrl, processedUrl] = await Promise.all([
        storage.signOriginal(job.originalKey),
        storage.signProcessed(job.processedKey),
      ]);

      return onFinish.OK({
        ...toJobSummary(job),
        text: job.text,
        images: { originalUrl, processedUrl },
      });
    } catch (err) {
      logger.error(err.stack);
      return onFinish.SERVICE_UNAVAILABLE('Could not fetch job');
    }
  };

  return {
    processPlate,
    getJob,
    listJobs,
  };
};
