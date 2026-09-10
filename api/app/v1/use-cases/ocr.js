export const Ocr = (dependencies) => {
  const {
    logger,
    randomUUID,
    repositories: { ocrJobs: OcrJobsRepository },
    services: { ocr, storage },
  } = dependencies;

  logger.trace('UseCase::Ocr - start');

  const buildKey = (assetCode, jobId, name) => `${assetCode}/${jobId}/${name}`;

  const isOcrFailure = (err) => Boolean(err.message?.includes('ocr-processor'));

  const processPlate = async ({ data, onFinish }) => {
    const { assetCode, imageBase64, contentType, rotation } = data;

    try {
      const jobId = randomUUID();
      const originalKey = buildKey(assetCode, jobId, 'original');
      const processedKey = buildKey(assetCode, jobId, 'processed.png');

      await storage.uploadOriginal({
        key: originalKey,
        body: imageBase64,
        contentType,
      });

      const result = await ocr.process({ imageBase64, rotation });
      const { text, fields, processed_image_base64: processedImage } = result;

      await storage.uploadProcessed({ key: processedKey, body: processedImage });

      const job = {
        _id: jobId,
        assetCode,
        status: 'completed',
        text,
        fields,
        originalKey,
        processedKey,
        createdAt: new Date().toISOString(),
      };
      await OcrJobsRepository.insertOne(job);

      return onFinish.CREATED({
        id: jobId,
        assetCode,
        status: 'completed',
        fields,
        text,
      });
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

      return onFinish.OK(
        jobs.map((job) => ({
          id: job._id,
          assetCode: job.assetCode,
          status: job.status,
          fields: job.fields,
          createdAt: job.createdAt,
        })),
      );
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
        id: job._id,
        assetCode: job.assetCode,
        status: job.status,
        fields: job.fields,
        text: job.text,
        images: { originalUrl, processedUrl },
        createdAt: job.createdAt,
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
