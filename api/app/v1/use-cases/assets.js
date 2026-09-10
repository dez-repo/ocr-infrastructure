import { evaluate, hasAnyReading, readingsFrom } from './telemetry-rules.js';

export const Assets = (dependencies) => {
  const {
    logger,
    repositories: { assets: AssetsRepository },
    services: { twin },
  } = dependencies;

  logger.trace('UseCase::Assets - start');

  const toAsset = (doc) => ({
    code: doc._id,
    type: doc.type,
    sector: doc.sector,
    manufacturer: doc.manufacturer,
    model: doc.model,
    expectedPlateFields: doc.expectedPlateFields,
    digitalTwin: Boolean(doc.digitalTwin),
    createdAt: doc.createdAt,
    updatedAt: doc.updatedAt,
  });

  const createAsset = async ({ data, onFinish }) => {
    const { code, type, sector, manufacturer, model, expectedPlateFields, digitalTwin } = data;

    try {
      const existing = await AssetsRepository.findOne({ _id: code });

      const alreadyExists = Boolean(existing);
      if (alreadyExists) {
        logger.warn(`asset already exists - ${code}`);
        return onFinish.CONFLICT('Asset already exists');
      }

      const now = new Date().toISOString();
      const asset = {
        _id: code,
        type,
        sector,
        manufacturer,
        model,
        expectedPlateFields: expectedPlateFields || [],
        digitalTwin: Boolean(digitalTwin),
        createdAt: now,
        updatedAt: now,
      };

      await AssetsRepository.insertOne(asset);

      return onFinish.CREATED(toAsset(asset));
    } catch (err) {
      logger.error(err.stack);
      return onFinish.SERVICE_UNAVAILABLE('Could not create asset');
    }
  };

  const listAssets = async ({ onFinish }) => {
    try {
      const assets = await AssetsRepository.find();
      return onFinish.OK(assets.map(toAsset));
    } catch (err) {
      logger.error(err.stack);
      return onFinish.SERVICE_UNAVAILABLE('Could not list assets');
    }
  };

  const getAsset = async ({ data, onFinish }) => {
    const { code } = data;

    try {
      const asset = await AssetsRepository.findOne({ _id: code });

      const isMissing = !asset;
      if (isMissing) {
        return onFinish.NOT_FOUND('Asset not found');
      }

      return onFinish.OK(toAsset(asset));
    } catch (err) {
      logger.error(err.stack);
      return onFinish.SERVICE_UNAVAILABLE('Could not fetch asset');
    }
  };

  const updateAsset = async ({ data, onFinish }) => {
    const { code, type, sector, manufacturer, model, expectedPlateFields, digitalTwin } = data;

    try {
      const existing = await AssetsRepository.findOne({ _id: code });

      const isMissing = !existing;
      if (isMissing) {
        return onFinish.NOT_FOUND('Asset not found');
      }

      const changes = {
        type,
        sector,
        manufacturer,
        model,
        expectedPlateFields: expectedPlateFields || [],
        digitalTwin: Boolean(digitalTwin),
        updatedAt: new Date().toISOString(),
      };

      await AssetsRepository.updateOne({ _id: code }, changes);

      return onFinish.OK(toAsset({ ...existing, ...changes }));
    } catch (err) {
      logger.error(err.stack);
      return onFinish.SERVICE_UNAVAILABLE('Could not update asset');
    }
  };

  const deleteAsset = async ({ data, onFinish }) => {
    const { code } = data;

    try {
      const existing = await AssetsRepository.findOne({ _id: code });

      const isMissing = !existing;
      if (isMissing) {
        return onFinish.NOT_FOUND('Asset not found');
      }

      await AssetsRepository.deleteOne({ _id: code });

      return onFinish.OK({ code });
    } catch (err) {
      logger.error(err.stack);
      return onFinish.SERVICE_UNAVAILABLE('Could not delete asset');
    }
  };

  // Ponte com o gêmeo digital Forzy: leitura ao vivo do sensor do ativo simulado.
  const getAssetTelemetry = async ({ data, onFinish }) => {
    const { code } = data;

    try {
      const asset = await AssetsRepository.findOne({ _id: code });

      const isMissing = !asset;
      if (isMissing) {
        return onFinish.NOT_FOUND('Asset not found');
      }

      const isConnected = Boolean(asset.digitalTwin);
      if (!isConnected) {
        return onFinish.NOT_FOUND('Asset is not connected to a digital twin');
      }

      const readings = readingsFrom(await twin.readTelemetry());

      const isEmpty = !hasAnyReading(readings);
      if (isEmpty) {
        return onFinish.FAILED_DEPENDENCY('Digital twin returned no readings');
      }

      return onFinish.OK({
        assetCode: code,
        source: 'forzy',
        receivedAt: new Date().toISOString(),
        readings,
        ...evaluate(readings),
      });
    } catch (err) {
      logger.error(err.stack);
      return onFinish.FAILED_DEPENDENCY('Digital twin telemetry unavailable');
    }
  };

  return {
    createAsset,
    listAssets,
    getAsset,
    updateAsset,
    deleteAsset,
    getAssetTelemetry,
  };
};
