import { combineSensors, evaluate, hasAnyReading, readingsFrom, worstLevel } from './telemetry-rules.js';

// Os dois sensores do Forzy (S1 e S2) medem o mesmo motor (ativo demo M-01).
const SENSOR_IDS = [1, 2];

const ANOMALY_LABELS = { temperatura: 'Temperatura', velocidade: 'Velocidade', aceleracao: 'Aceleração' };

const anomalyAlert = ({ sensor, metric, value, expected }) =>
  `Anomalia (XGBoost) S${sensor} · ${ANOMALY_LABELS[metric] ?? metric}: ${value} (esperado ${expected})`;

const toSensor = (sensor, reading) => {
  const readings = readingsFrom(reading);
  return { sensor, receivedAt: reading.timestamp, readings, ...evaluate(readings) };
};

const latestTimestamp = (sensors) =>
  new Date(Math.max(...sensors.map(({ receivedAt }) => new Date(receivedAt ?? Date.now()).getTime()))).toISOString();

export const Assets = (dependencies) => {
  const {
    logger,
    repositories: { assets: AssetsRepository, motorForzy: MotorForzyRepository },
    services: { anomaly: AnomalyService },
  } = dependencies;

  // Detector indisponível não derruba a telemetria: só não há análise de anomalia.
  const detectAnomaly = () =>
    AnomalyService.detect().catch((err) => {
      logger.warn(`anomaly detector unavailable: ${err.message}`);
      return null;
    });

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

  // Ponte com o gêmeo digital Forzy: última leitura gravada pelo Node-RED na coleção Motor_Forzy.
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

      const [latest, anomaly] = await Promise.all([
        Promise.all(SENSOR_IDS.map((id) => MotorForzyRepository.findLatestBySensor(id))),
        detectAnomaly(),
      ]);

      const sensors = SENSOR_IDS.map((id, index) => ({ id, reading: latest[index] }))
        .filter(({ reading }) => Boolean(reading) && hasAnyReading(readingsFrom(reading)))
        .map(({ id, reading }) => toSensor(id, reading));

      const isEmpty = sensors.length === 0;
      if (isEmpty) {
        return onFinish.FAILED_DEPENDENCY('Digital twin returned no readings');
      }

      const motor = combineSensors(sensors);
      const anomalies = anomaly?.anomalies ?? [];
      const hasAnomaly = anomalies.length > 0;

      return onFinish.OK({
        assetCode: code,
        source: 'motor_forzy',
        receivedAt: latestTimestamp(sensors),
        readings: motor.readings,
        levels: motor.levels,
        status: hasAnomaly ? worstLevel([motor.status, 'atencao']) : motor.status,
        alerts: [...motor.alerts, ...anomalies.map(anomalyAlert)],
        sensors,
        anomaly,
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
