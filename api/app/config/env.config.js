import 'dotenv/config';

const {
  APP_SECRET,
  LOG_LEVEL,
  PORT,
  AUTH_USERNAME,
  AUTH_PASSWORD,
  AUTH_TOKEN_TTL,
  MONGO_CONNECTION_TYPE,
  MONGO_USER,
  MONGO_PASS,
  MONGO_HOST,
  MONGO_PORT,
  MONGO_DB,
  OCR_JOBS_COLLECTION,
  ASSETS_COLLECTION,
  MOTOR_FORZY_COLLECTION,
  MOTOR_FORZY_DB,
  OCR_PROCESSOR_URL,
  TWIN_TELEMETRY_URL,
  ANOMALY_DETECTOR_URL,
  SEED_DEMO_DATA,
} = process.env;

const EIGHT_HOURS = 8 * 60 * 60;

const config = {
  app: {
    port: PORT,
    logLevel: LOG_LEVEL,
    secret: APP_SECRET,
    ocrProcessorUrl: OCR_PROCESSOR_URL,
    twinTelemetryUrl: TWIN_TELEMETRY_URL,
    anomalyDetectorUrl: ANOMALY_DETECTOR_URL,
  },
  auth: {
    username: AUTH_USERNAME,
    password: AUTH_PASSWORD,
    tokenTtlSeconds: Number(AUTH_TOKEN_TTL) || EIGHT_HOURS,
  },
  seed: {
    demoData: SEED_DEMO_DATA === 'true',
  },
  db: {
    databaseURL: `${
      MONGO_CONNECTION_TYPE}${
      MONGO_USER}:${
      MONGO_PASS}@${
      MONGO_HOST}:${
      MONGO_PORT}/${
      MONGO_DB}?authSource=admin`,
    collections: {
      ocrJobs: OCR_JOBS_COLLECTION,
      assets: ASSETS_COLLECTION,
      motorForzy: MOTOR_FORZY_COLLECTION,
      // Banco onde o Node-RED grava Motor_Forzy (padrão: o mesmo MONGO_DB).
      motorForzyDatabase: MOTOR_FORZY_DB || MONGO_DB,
    },
  },
};

export default Object.freeze(config);
